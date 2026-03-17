# -*- coding: utf-8 -*-
"""
GIF 파일을 MP4 동영상으로 변환
"""

import os
from pathlib import Path

def convert_gifs_to_mp4():
    """설득용 리뷰 폴더의 모든 GIF를 MP4로 변환"""

    base_path = r'//gromeet/11. 유비드/피에이치하비/05. 마케팅/02. 리뷰/리뷰/설득용 리뷰'

    # 모든 GIF 파일 찾기
    gif_files = []
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.lower().endswith('.gif'):
                gif_files.append(os.path.join(root, file))

    print(f'총 {len(gif_files)}개 GIF 파일 발견')

    if not gif_files:
        print('변환할 GIF 파일이 없습니다.')
        return

    # imageio로 변환 (가장 간단한 방법)
    print('imageio를 사용하여 변환합니다...\n')
    convert_with_imageio(gif_files)


def convert_with_imageio(gif_files):
    """imageio를 사용하여 GIF를 MP4로 변환"""
    import imageio
    import numpy as np

    success_count = 0

    for gif_path in gif_files:
        # 출력 파일명 생성
        mp4_path = gif_path.rsplit('.', 1)[0]
        mp4_path = mp4_path.replace(' (gif)', '')
        mp4_path += '.mp4'

        print(f'변환 중: {os.path.basename(gif_path)}')

        try:
            # GIF 읽기
            reader = imageio.get_reader(gif_path)
            fps = reader.get_meta_data().get('fps', 10)  # 기본 10fps

            # MP4로 쓰기
            writer = imageio.get_writer(mp4_path, fps=fps, codec='libx264', pixelformat='yuv420p')

            for frame in reader:
                # RGBA를 RGB로 변환 (알파 채널 제거)
                if frame.shape[-1] == 4:  # RGBA
                    frame = frame[:, :, :3]  # RGB만 사용
                # 그레이스케일을 RGB로 변환
                elif len(frame.shape) == 2 or frame.shape[-1] == 1:
                    frame = np.stack([frame] * 3, axis=-1)

                writer.append_data(frame)

            writer.close()
            reader.close()

            print(f'  [OK] 완료: {os.path.basename(mp4_path)}')
            success_count += 1

        except Exception as e:
            print(f'  [ERROR] 오류: {e}')

    print(f'\n완료! {success_count}/{len(gif_files)}개 파일 변환됨')


def convert_with_ffmpeg(gif_files):
    """ffmpeg를 사용하여 GIF를 MP4로 변환"""
    import subprocess

    success_count = 0

    for gif_path in gif_files:
        # 출력 파일명 생성 (gif를 mp4로 교체)
        mp4_path = gif_path.rsplit('.', 1)[0]
        # " (gif)" 부분 제거
        mp4_path = mp4_path.replace(' (gif)', '')
        mp4_path += '.mp4'

        print(f'\n변환 중: {os.path.basename(gif_path)}')

        try:
            # ffmpeg로 변환 (고품질 설정)
            cmd = [
                'ffmpeg',
                '-i', gif_path,
                '-movflags', 'faststart',
                '-pix_fmt', 'yuv420p',
                '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2',  # 짝수 크기로 조정
                '-y',  # 덮어쓰기
                mp4_path
            ]

            result = subprocess.run(cmd,
                                  capture_output=True,
                                  text=True,
                                  timeout=30)

            if result.returncode == 0:
                print(f'  ✓ 완료: {os.path.basename(mp4_path)}')
                success_count += 1

                # 원본 GIF 삭제 (선택사항)
                # os.remove(gif_path)
                # print(f'  원본 GIF 삭제됨')
            else:
                print(f'  ✗ 실패: {result.stderr}')

        except Exception as e:
            print(f'  ✗ 오류: {e}')

    print(f'\n완료! {success_count}/{len(gif_files)}개 파일 변환됨')


def convert_with_moviepy(gif_files):
    """moviepy를 사용하여 GIF를 MP4로 변환"""
    try:
        from moviepy.editor import VideoFileClip
    except ImportError:
        try:
            from moviepy import VideoFileClip
        except ImportError:
            print('moviepy를 불러올 수 없습니다.')
            return

    success_count = 0

    for gif_path in gif_files:
        # 출력 파일명 생성
        mp4_path = gif_path.rsplit('.', 1)[0]
        mp4_path = mp4_path.replace(' (gif)', '')
        mp4_path += '.mp4'

        print(f'\n변환 중: {os.path.basename(gif_path)}')

        try:
            clip = VideoFileClip(gif_path)
            clip.write_videofile(mp4_path,
                               codec='libx264',
                               audio=False,
                               logger=None)  # 진행률 표시 억제
            clip.close()

            print(f'  ✓ 완료: {os.path.basename(mp4_path)}')
            success_count += 1

        except Exception as e:
            print(f'  ✗ 오류: {e}')

    print(f'\n완료! {success_count}/{len(gif_files)}개 파일 변환됨')


if __name__ == "__main__":
    convert_gifs_to_mp4()
