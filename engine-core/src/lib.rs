//! Experimental pure routing contract. No process spawning, downloads, I/O,
//! credential access or scene mutations. Inventory must be probed per host.
#![forbid(unsafe_code)]

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Platform { Linux, Windows }

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Engine {
    LibreDwg, FreeCad, TimberPlanner, Baku, Blender, Pascal, ThreeJs,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Job {
    ConvertDwg, PreciseCad, TimberLayout, VisualEdit, Render, PascalReview,
    WebPreview, Assemble,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Inventory {
    pub platform: Platform,
    pub healthy: Vec<Engine>,
    /// Baku visual editing must pass an adapter session + rollback probe on
    /// THIS host; finding a binary alone must not enable it.
    pub baku_session_verified: bool,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Budget {
    /// Host measurements/limits supplied by caller (not estimates of engines).
    pub available_mib: u32,
    pub reserve_mib: u32,
    pub requested_peak_mib: u32,
    pub heavy_job_running: bool,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Hold {
    WrongPlatform, Unavailable, InsufficientMemory, Busy,
    AssemblyNotReviewed, InvalidBudget,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Decision {
    Route(Engine),
    Hold(Hold),
}

pub struct Request<'a> {
    pub platform: Platform,
    pub job: Job,
    pub revision: &'a str,
    /// Only an independently recorded operator approval for this exact
    /// manifest revision may be mapped here. This field is not the approval UI.
    pub approved_assembly_revision: Option<&'a str>,
    pub budget: Budget,
}

pub fn route(inventory: &Inventory, request: &Request<'_>) -> Decision {
    if inventory.platform != request.platform {
        return Decision::Hold(Hold::WrongPlatform);
    }
    if request.job == Job::Assemble
        && (request.revision.is_empty()
            || request.approved_assembly_revision != Some(request.revision)) {
        return Decision::Hold(Hold::AssemblyNotReviewed);
    }
    let b = request.budget;
    if b.requested_peak_mib == 0 {
        return Decision::Hold(Hold::InvalidBudget);
    }
    // WebPreview and TimberLayout need a budget too, but are not heavy
    // engine launches. Everything else is serialized by this first policy.
    let heavy = !matches!(request.job, Job::WebPreview | Job::TimberLayout);
    if heavy && b.heavy_job_running {
        return Decision::Hold(Hold::Busy);
    }
    if b.requested_peak_mib > b.available_mib.saturating_sub(b.reserve_mib) {
        return Decision::Hold(Hold::InsufficientMemory);
    }
    let has = |engine: Engine| inventory.healthy.contains(&engine);
    let preferred = match request.job {
        Job::ConvertDwg => Engine::LibreDwg,
        Job::PreciseCad => Engine::FreeCad,
        Job::TimberLayout => Engine::TimberPlanner,
        Job::VisualEdit if inventory.baku_session_verified && has(Engine::Baku) => Engine::Baku,
        Job::VisualEdit | Job::Render | Job::Assemble => Engine::Blender,
        Job::PascalReview => Engine::Pascal,
        Job::WebPreview => Engine::ThreeJs,
    };
    if has(preferred) { Decision::Route(preferred) } else { Decision::Hold(Hold::Unavailable) }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn inv(platform: Platform) -> Inventory {
        Inventory { platform, healthy: vec![Engine::LibreDwg, Engine::FreeCad,
            Engine::TimberPlanner, Engine::Baku, Engine::Blender, Engine::Pascal,
            Engine::ThreeJs], baku_session_verified: true }
    }
    fn req(job: Job, platform: Platform) -> Request<'static> {
        Request { platform, job, revision:"r7", approved_assembly_revision:None,
            budget:Budget { available_mib:4096,reserve_mib:1024,
                requested_peak_mib:512,heavy_job_running:false } }
    }

    #[test]
    fn platform_isolation() {
        for (a,b) in [(Platform::Linux,Platform::Windows),(Platform::Windows,Platform::Linux)] {
            assert_eq!(route(&inv(a),&req(Job::VisualEdit,b)), Decision::Hold(Hold::WrongPlatform));
        }
    }
    #[test]
    fn routes_cad_without_visual_fallback() {
        let mut i=inv(Platform::Linux);
        let r=req(Job::PreciseCad,Platform::Linux);
        assert_eq!(route(&i,&r),Decision::Route(Engine::FreeCad));
        i.healthy.retain(|e| *e!=Engine::FreeCad);
        assert_eq!(route(&i,&r),Decision::Hold(Hold::Unavailable));
    }
    #[test]
    fn baku_is_optional_when_session_probe_fails() {
        let mut i=inv(Platform::Windows);
        let r=req(Job::VisualEdit,Platform::Windows);
        assert_eq!(route(&i,&r),Decision::Route(Engine::Baku));
        i.baku_session_verified=false;
        assert_eq!(route(&i,&r),Decision::Route(Engine::Blender));
        i.healthy.retain(|e| *e!=Engine::Blender);
        assert_eq!(route(&i,&r),Decision::Hold(Hold::Unavailable));
    }
    #[test]
    fn assembly_must_match_reviewed_revision() {
        let i=inv(Platform::Linux);
        let mut r=req(Job::Assemble,Platform::Linux);
        assert_eq!(route(&i,&r),Decision::Hold(Hold::AssemblyNotReviewed));
        r.approved_assembly_revision=Some("r6");
        assert_eq!(route(&i,&r),Decision::Hold(Hold::AssemblyNotReviewed));
        r.approved_assembly_revision=Some("r7");
        assert_eq!(route(&i,&r),Decision::Route(Engine::Blender));
    }
    #[test]
    fn memory_and_heavy_job_guard() {
        let i=inv(Platform::Linux);
        let mut r=req(Job::VisualEdit,Platform::Linux);
        r.budget.available_mib=900;
        assert_eq!(route(&i,&r),Decision::Hold(Hold::InsufficientMemory));
        r.budget.available_mib=4096;
        r.budget.heavy_job_running=true;
        assert_eq!(route(&i,&r),Decision::Hold(Hold::Busy));
        r.job=Job::TimberLayout;
        assert_eq!(route(&i,&r),Decision::Route(Engine::TimberPlanner));
    }
    #[test]
    fn other_routes_and_invalid_budget() {
        let i=inv(Platform::Windows);
        for (job,engine) in [(Job::ConvertDwg,Engine::LibreDwg),
            (Job::TimberLayout,Engine::TimberPlanner),(Job::Render,Engine::Blender),
            (Job::PascalReview,Engine::Pascal),(Job::WebPreview,Engine::ThreeJs)] {
            assert_eq!(route(&i,&req(job,Platform::Windows)),Decision::Route(engine));
        }
        let mut r=req(Job::WebPreview,Platform::Windows);
        r.budget.requested_peak_mib=0;
        assert_eq!(route(&i,&r),Decision::Hold(Hold::InvalidBudget));
    }
}
