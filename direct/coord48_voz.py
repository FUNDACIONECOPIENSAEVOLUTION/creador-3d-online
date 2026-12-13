"""Dictado local de una plantilla. Sin micrófono persistente ni descargas."""
from pathlib import Path
import argparse,sys,subprocess,json,wave
from coord48 import brief,HERE
def transcribe(wav,model):
    with wave.open(str(wav),'rb') as stream:
        if (stream.getnchannels(),stream.getsampwidth(),stream.getframerate(),stream.getcomptype())!=(1,2,16000,'NONE') or not 0<stream.getnframes()<=16000*90:
            raise ValueError("Se requiere WAV PCM mono 16 bits a 16 kHz de hasta 90 segundos")
        if not model.is_dir():raise ValueError("Falta el modelo Vosk local en español")
        from vosk import Model,KaldiRecognizer
        rec=KaldiRecognizer(Model(str(model)),16000)
        phrases=[]
        while chunk:=stream.readframes(4000):
            if rec.AcceptWaveform(chunk):phrases.append(json.loads(rec.Result())['text'])
        phrases.append(json.loads(rec.FinalResult())['text'])
        return ' '.join(phrases).strip()
def main():
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--wav',type=Path);g.add_argument('--transcripcion')
    p.add_argument('--vosk',type=Path);p.add_argument('--blender',action='store_true')
    a=p.parse_args()
    if a.wav and not a.vosk:p.error('Indica la ruta del modelo existente mediante --vosk')
    text=transcribe(a.wav,a.vosk) if a.wav else a.transcripcion
    brief(text)
    subprocess.run([sys.executable,str(HERE/'coord48.py'),'--texto',text]+(['--blender'] if a.blender else []),check=True)
if __name__=='__main__':main()