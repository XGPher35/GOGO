"""Gemini Alnilam narration, using only Python's standard library.

Configure GEMINI_API_KEY locally; credentials are never written to the project.
"""
import argparse
import base64
import io
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request
import wave

STYLE = 'serious, not overly enthusiastic and efficient, steady. fast paced.'
ENDPOINT = 'https://generativelanguage.googleapis.com/v1beta/interactions'

def validate(text, max_words=125):
    text = text.strip()
    if not text:
        raise ValueError('Narration is empty.')
    if re.search(r'\[[^\]]*\]|\b(?:TODO|TBD|PLACEHOLDER)\b', text, re.I):
        raise ValueError('Finish the narration first: a placeholder or stage direction remains.')
    # Rulebook (Nov 21): a loop "So" is allowed only AFTER a finished punchline sentence, never in place of it.
    if re.search(r'\bSo[\s—–.!-]*$', text, re.I) and not re.search(r'[.!?]["”’]?\s+So[\s.]*$', text):
        raise ValueError('Land the punchline first: the loop “So” must follow a complete sentence.')
    count = len(text.split())
    if count > max_words:
        raise ValueError(f'{count} words exceeds the {max_words}-word limit (default 125; pass --max-words for the longer-video test, creator 2026-12-02).')
    return text, count

def payload(text, voice='Alnilam', style=STYLE, model='gemini-3.8-flash-tts'):
    return {'model': model, 'input': [{'type': 'user_input', 'content': [{
        'type': 'text', 'text': text,
        'annotations': [{'type': 'speech_metadata', 'style': style}],
    }]}], 'response_format': {'type': 'audio'},
        'generation_config': {'speech_config': [{'voice': voice}]}}

def extract_audio(response):
    outputs = [response.get('output_audio', {})]
    for step in response.get('steps', []):
        if step.get('type') == 'model_output':
            outputs.extend(c for c in step.get('content', []) if c.get('type') == 'audio')
    for item in reversed(outputs):
        if item.get('data'):
            raw = base64.b64decode(item['data'], validate=True)
            if not (raw.startswith(b'RIFF') and raw[8:12] == b'WAVE'):
                mime = item.get('mime_type', item.get('mimeType', ''))
                if not any(x in mime.lower() for x in ('pcm', 'l16')):
                    raise ValueError(f'Expected WAV audio; received {mime or "unknown format"}.')
                rate = re.search(r'rate=(\d+)', mime)
                buffer = io.BytesIO()
                with wave.open(buffer, 'wb') as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(int(rate.group(1)) if rate else 24000)
                    wav.writeframes(raw)
                raw = buffer.getvalue()
            with wave.open(io.BytesIO(raw), 'rb') as wav:
                seconds = wav.getnframes() / wav.getframerate()
            if not 0 < seconds < 60:
                raise ValueError(f'Audio duration {seconds:.2f}s is outside 0–60s.')
            return raw, seconds
    raise ValueError('Google returned no audio. No output file was written.')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--script', type=Path, help='Approved, complete narration text file')
    source.add_argument('--text', help='A short pickup line')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--voice', default='Alnilam')
    parser.add_argument('--style', default=STYLE)
    parser.add_argument('--model', default='gemini-3.8-flash-tts')
    parser.add_argument('--check', action='store_true', help='Validate locally without an API request')
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--max-words', type=int, default=125, help='Word cap; raise for longer videos (creator OK 2026-12-02)')
    args = parser.parse_args()
    text, count = validate(args.script.read_text(encoding='utf-8') if args.script else args.text, args.max_words)
    if args.check:
        print(f'PASS: {count} words; {args.voice}; approved-script input ready. No API call made.')
        return
    if args.out.suffix.lower() != '.wav':
        raise ValueError('Use a .wav output filename.')
    manifest = args.out.with_suffix('.voice.json')
    if not args.force and (args.out.exists() or manifest.exists()):
        raise ValueError('Output exists. Choose a new name or explicitly pass --force.')
    key = os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY')
    if not key:
        raise ValueError('Configure GEMINI_API_KEY locally, then run from your normal terminal.')
    request = urllib.request.Request(ENDPOINT,
        data=json.dumps(payload(text, args.voice, args.style, args.model)).encode(),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': key}, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        raise ValueError(f'Google API returned HTTP {error.code}; no automatic retry or file overwrite.') from None
    raw, seconds = extract_audio(result)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.out.with_suffix('.wav.part')
    try:
        temporary.write_bytes(raw)
        os.replace(temporary, args.out)
    finally:
        temporary.unlink(missing_ok=True)
    manifest.write_text(json.dumps({'voice': args.voice, 'model': args.model, 'style': args.style,
        'script': text, 'words': count, 'duration_seconds': seconds,
        'transcript_verification': 'pending: transcribe generated audio and compare before editing'},
        ensure_ascii=False, indent=2) + '\n')
    print(f'Saved {args.out}: {seconds:.2f}s, {args.voice}. Verify the spoken transcript before editing.')

if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, urllib.error.URLError) as error:
        print(f'Voice generation stopped: {error}', file=sys.stderr)
        sys.exit(1)
