#!/usr/bin/env python3
"""기사별 음원을 앱 자산으로 만들고, 통음원 안에서의 위치(초)를 계산한다.

1. tools/audio_articles.json 의 원본 mp3(네이버 MYBOX 'K34' 공유 폴더에서 내려받은 파일)를
   assets/audio/{호수}/ 로 96kbps mp3로 다시 넣는다.
2. 챕터 통음원(*_Total.mp3)과 기사별 음원을 16kHz 모노로 풀어 상호상관으로
   기사별 음원이 통음원에서 시작하는 초를 찾는다(총음원 = 기사 음원을 쪽 순서로 이어 붙인 파일).
3. 한 파일이 두 쪽을 함께 읽는 경우(11월 1챕터 4·5쪽, 12월 1챕터 2·3쪽)는
   두 쪽 글자 수 비율로 나눈 지점을 쓴다(audio_articles.json 의 until/from).
4. 결과를 data/issues.json 에 pageStarts(1~8쪽 시작 초)와 articles(기사별 파일·구간)로 쓴다.

사용: python3 tools/build_audio.py --raw ../tfk_audio_raw --write
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 16000
BITRATE = '96k'


def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def duration(path):
    return float(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]
    ).decode().strip())


def decode(path, sr=SR):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr),
                          '-f', 's16le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.int16).astype(np.float32)


def find_offset(total, part, expected, window=4.0, probe=6.0, skip=2.0):
    sr = SR
    a = part[int(skip * sr):int((skip + probe) * sr)]
    lo = max(0, int((expected - window) * sr))
    hi = min(len(total), int((expected + window + probe) * sr))
    seg = total[lo:hi]
    n = len(a)
    if n == 0 or len(seg) < n + 1:
        return expected
    size = 1 << int(np.ceil(np.log2(len(seg) + n)))
    fa = np.fft.rfft(a, size)
    fs = np.fft.rfft(seg, size)
    corr = np.fft.irfft(fs * np.conj(fa), size)[:len(seg) - n + 1]
    csum = np.concatenate([[0.0], np.cumsum(seg.astype(np.float64) ** 2)])
    energy = np.sqrt(np.maximum(csum[n:] - csum[:-n], 1e-6))
    best = int(np.argmax(corr / energy))
    return (lo + best) / sr - skip


def encode(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-c:a', 'libmp3lame', '-b:a', BITRATE,
         '-ar', '44100', '-ac', '2', '-map_metadata', '-1', dst])


def build(raw_dir, write=False):
    cfg_path = os.path.join(ROOT, 'tools', 'audio_articles.json')
    with open(cfg_path) as f:
        cfg = json.load(f)['issues']
    out = {}
    for issue, spec in cfg.items():
        raw = os.path.join(raw_dir, spec['rawDir'])
        adir = os.path.join(ROOT, 'assets', 'audio', issue)
        # 1) 인코딩
        for a in spec['articles']:
            dst = os.path.join(adir, a['out'])
            if write or not os.path.exists(dst):
                encode(os.path.join(raw, a['file']), dst)
        total_raw = os.path.join(raw, spec['rawTotal'])
        total_dst = os.path.join(adir, 'total.mp3')
        if write or not os.path.exists(total_dst):
            encode(total_raw, total_dst)

        # 2) 통음원에서 기사 음원 위치 찾기 (파일 단위로 한 번만)
        total_pcm = decode(total_dst)
        total_dur = duration(total_dst)
        file_start, file_dur = {}, {}
        cursor = 0.0
        for a in spec['articles']:
            if a['file'] in file_start:
                continue
            p = os.path.join(adir, a['out'])
            pcm = decode(p)
            file_dur[a['file']] = duration(p)
            file_start[a['file']] = find_offset(total_pcm, pcm, cursor)
            cursor = file_start[a['file']] + file_dur[a['file']]

        # 3) 기사 구간
        articles = []
        for a in spec['articles']:
            fs = file_start[a['file']]
            fd = file_dur[a['file']]
            lo = a.get('from', 0.0) * fd
            hi = a.get('until', 1.0) * fd
            articles.append({
                'page': a['page'],
                'title': a['title'],
                'titleKo': a['titleKo'],
                'file': issue + '/' + a['out'],
                'offset': round(lo, 2),
                'duration': round(hi - lo, 2),
                'start': round(fs + lo, 2),
                'end': round(fs + hi, 2),
                'partial': bool(a.get('from') or a.get('until')),
            })
        pages = {}
        for a in articles:
            pages.setdefault(a['page'], a['start'])
        page_starts = [round(pages.get(n, 0.0), 2) for n in range(1, 9)]
        page_starts[0] = 0.0
        out[issue] = {
            'audio': 'assets/audio/%s/total.mp3' % issue,
            'audioDuration': round(total_dur, 2),
            'pageStarts': page_starts,
            'articles': articles,
        }
        print('==', issue, 'total', round(total_dur, 2))
        for a in articles:
            print('   p%d %7.2f-%7.2f  (+%6.2f) %-30s %s' % (
                a['page'], a['start'], a['end'], a['offset'], a['title'], a['file']))
        print('   pageStarts', page_starts)
    if write:
        with open(os.path.join(ROOT, 'tools', 'audio_map.json'), 'w') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', default=os.path.join(ROOT, '..', '..', 'work', 'tfk_audio_raw'))
    ap.add_argument('--write', action='store_true')
    args = ap.parse_args()
    build(args.raw, args.write)
