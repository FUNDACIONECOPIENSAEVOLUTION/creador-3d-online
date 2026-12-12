"""Diagnóstico local de solo lectura para el panel EcoBlend Linux."""
import http.client
import json
import time


def diagnose(data, now):
    if not data.get("receiver"):
        return "Receptor inactivo. Revisar el panel."
    if data.get("last_error"):
        return "Falló la consulta al buzón. Revisar last_error."
    success = data.get("last_success")
    if success is None:
        return "Sin consulta exitosa registrada en esta sesión."
    if not 0 <= now - success <= 40:
        return "Consulta sin actualizar o reloj desajustado."
    return "Buzón leído recientemente. Ejecución sin comprobar."


def main():
    conn = http.client.HTTPConnection("127.0.0.1", 8787, timeout=4)
    try:
        conn.request("GET", "/health")
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"HTTP {response.status}")
        data = json.loads(response.read(16384))
        if not isinstance(data, dict) or type(data.get("receiver")) is not bool:
            raise ValueError("Respuesta de panel desconocida")
        keys = ("receiver", "persistent", "last_poll", "last_success", "last_error", "last_job")
        print(diagnose(data, time.time()))
        print(json.dumps({k: data.get(k) for k in keys}, ensure_ascii=False))
    except (OSError, http.client.HTTPException, ValueError, TypeError) as exc:
        raise SystemExit(f"Panel local sin verificar: {exc}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
