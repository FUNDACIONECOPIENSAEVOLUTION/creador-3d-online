import unittest
from unittest.mock import patch
from pathlib import Path
import studio_launcher_integrated_linux as launcher

class LauncherTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(launcher.core_state(lambda p:False,lambda p:False),"stopped")
    def test_complete(self):
        self.assertEqual(launcher.core_state(lambda p:True,lambda p:True),"existing")
    def test_partial(self):
        self.assertEqual(launcher.core_state(lambda p:p==8787,lambda p:True),"conflict")
    def test_wrong_service(self):
        self.assertEqual(launcher.core_state(lambda p:True,lambda p:p!=8788),"conflict")
    def test_reopen_no_subprocess(self):
        with patch.object(launcher,"core_state",return_value="existing"), patch.object(launcher,"reopen") as open_existing, patch.object(launcher.subprocess,"Popen") as spawn, patch.object(launcher.sys,"argv",["launcher"]):
            launcher.main()
            open_existing.assert_called_once()
            spawn.assert_not_called()
    def test_mcp_missing(self):
        with patch.object(Path,"is_file",return_value=False),patch.object(launcher.subprocess,"run") as run:
            self.assertEqual(launcher.check_mcp(Path("/nonexistent"),Path("/nonexistent/node")),1)
            run.assert_not_called()

    def test_wrong_platform_fails_before_probe(self):
        with patch.object(launcher.sys,"platform","win32"), patch.object(launcher,"core_state") as probe:
            with self.assertRaises(SystemExit):
                launcher.main()
            probe.assert_not_called()
    def test_studio_only_never_probes_agent(self):
        with patch.object(Path,"is_file") as probe:
            self.assertFalse(launcher.should_start_ecoagent(Path("/agent"),Path("/node"),True))
            probe.assert_not_called()
    def test_integrated_agent_requires_both_files(self):
        with patch.object(Path,"is_file",side_effect=[True,True]):
            self.assertTrue(launcher.should_start_ecoagent(Path("/agent"),Path("/node")))
        with patch.object(Path,"is_file",return_value=False):
            self.assertFalse(launcher.should_start_ecoagent(Path("/agent"),Path("/node")))

if __name__=="__main__": unittest.main()
