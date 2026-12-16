#!/usr/bin/env python3
"""기사별(쪽별) 음원을 앱 자산으로 만든다.

- 통음원(total.mp3)은 쓰지 않는다. 각 쪽의 기사별로 자른 음원만 둔다.
- tools/audio_articles.json 의 원본 mp3(네이버 MYBOX 'K34' 공유 폴더)를
  assets/audio/{호수}/ 로 96kbps mp3로 다시 넣는다.
- 한 파일이 두 쪽을 함께 읽는 경우(11월 1챕터 4·5쪽, 12월 1챕터 2·3쪽)는
  audio_articles.json 의 cutFrom/cutTo(초, 실제 문장 사이 무음 구간)로
  페이지별 파일 두 개로 잘라 넣는다.
- 결과를 tools/audio_map.json 과 data/issues.json 의 articles
  (page·title·titleKo·file·offset·duration)에 쓴다.

사용: python3 tools/build_audio.py --raw ../tfk_audio_raw --write
      python3 tools/build_audio.py --raw ../tfk_audio_raw --write --force  (모두 다시 인코딩)
"""
import argparse
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BITRATE = '96k'


def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def duration(path):
    return float(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]
    ).decode().strip())


def encode(src, dst, start=None, end=None):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', src]
    if start is not None and start > 0:
        cmd += ['-ss', '%.3f' % start]
    if end is not None:
        cmd += ['-t', '%.3f' % (end - (start or 0.0))]
    cmd += ['-c:a', 'libmp3lame', '-b:a', BITRATE,
            '-ar', '44100', '-ac', '2', '-map_metadata', '-1', dst]
    run(cmd)


def build(raw_dir, write=False, force=False):
    cfg_path = os.path.join(ROOT, 'tools', 'audio_articles.json')
    with open(cfg_path) as f:
        cfg = json.load(f)['issues']
    out = {}
    for issue, spec in cfg.items():
        raw = os.path.join(raw_dir, spec['rawDir'])
        adir = os.path.join(ROOT, 'assets', 'audio', issue)
        articles = []
        for a in spec['articles']:
            dst = os.path.join(adir, a['out'])
            start = a.get('cutFrom')
            end = a.get('cutTo')
            cut = start is not None or end is not None
            if force or cut or not os.path.exists(dst):
                encode(os.path.join(raw, a['file']), dst, start, end)
            dur = duration(dst)
            articles.append({
                'page': a['page'],
                'title': a['title'],
                'titleKo': a['titleKo'],
                'file': issue + '/' + a['out'],
                'offset': 0.0,
                'duration': round(dur, 2),
            })
        out[issue] = {'articles': articles}
        print('==', issue, 'articles', len(articles), 'total %.2fs' % sum(x['duration'] for x in articles))
        for x in articles:
            print('   p%d %7.2f  %-30s %s' % (x['page'], x['duration'], x['title'], x['file']))
    if write:
        with open(os.path.join(ROOT, 'tools', 'audio_map.json'), 'w') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        issues_path = os.path.join(ROOT, 'data', 'issues.json')
        with open(issues_path, encoding='utf-8') as f:
            data = json.load(f)
        for y in data.get('years', []):
            for m in y.get('months', []):
                for it in m.get('issues', []):
                    if it['id'] not in out:
                        continue
                    it['articles'] = out[it['id']]['articles']
                    it['audioReady'] = True
                    it.pop('audio', None)
                    it.pop('audioDuration', None)
                    it.pop('pageStarts', None)
        with open(issues_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', default=os.path.join(ROOT, '..', 'tfk_audio_raw'))
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args()
    build(args.raw, args.write, args.force)
