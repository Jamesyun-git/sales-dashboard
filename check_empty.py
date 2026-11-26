"""0건 점검 스크립트 (13주차 hook 시연용)

app.py가 데이터 0건 상황에서도 깨지지 않고 안내 문구를 보여 주는지 자동으로 시험한다.

- 직접 실행: python check_empty.py [앱 파일 경로]   (기본값: 같은 폴더의 app.py)
- hook으로 실행: Claude Code가 파일을 고친 직후(PostToolUse) 자동 실행된다.
  고친 파일이 app.py가 아니면 아무것도 하지 않는다.

결과
- 통과: 종료 코드 0
- 실패: 종료 코드 2 + 실패 이유를 stderr에 출력
  (Claude Code는 PostToolUse hook이 종료 코드 2로 끝나면 stderr 내용을 Claude에게 보여 준다)
"""
import json
import logging
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def edited_file_from_hook():
    """hook으로 실행되면 Claude Code가 stdin으로 보내는 JSON에서 고친 파일 경로를 꺼낸다."""
    if sys.stdin is None or sys.stdin.isatty():
        return None
    try:
        data = json.loads(sys.stdin.read().lstrip("﻿"))
    except Exception:
        return None
    return (data.get("tool_input") or {}).get("file_path")


def messages(at):
    """화면에 나온 안내(info·warning·error) 문구를 모두 모은다."""
    return [m.value for m in list(at.info) + list(at.warning) + list(at.error)]


def check_app(app_path):
    """실패 이유 목록을 돌려준다. 빈 목록이면 통과."""
    # Streamlit의 경고 로그가 실패 메시지에 섞이지 않도록 경고 이하 로그를 끈다
    logging.disable(logging.WARNING)
    from streamlit.testing.v1 import AppTest

    os.chdir(app_path.parent)  # 앱이 데이터 파일을 같은 폴더에서 찾도록
    problems = []

    # 시험 1: 데이터 파일이 비어 있을 때 (헤더만 있는 empty.csv)
    os.environ["SALES_DATA"] = "empty.csv"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.run()
    if at.exception:
        problems.append("빈 데이터 파일(empty.csv)에서 앱이 오류로 멈췄습니다: " + at.exception[0].value)
    elif not messages(at):
        problems.append("빈 데이터 파일(empty.csv)일 때 안내 문구가 화면에 나오지 않습니다.")

    # 시험 2: 정상 데이터에서 지역을 모두 선택 해제했을 때 (조건 결과 0건)
    os.environ["SALES_DATA"] = "sales_sample.csv"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.run()
    if at.exception:
        problems.append("정상 데이터에서 앱이 오류로 멈췄습니다: " + at.exception[0].value)
    elif len(at.multiselect) == 0:
        problems.append("지역을 고르는 multiselect 위젯을 찾지 못했습니다.")
    else:
        at.multiselect[0].set_value([]).run()
        if at.exception:
            problems.append("지역을 모두 해제하자 앱이 오류로 멈췄습니다: " + at.exception[0].value)
        elif not messages(at):
            problems.append("지역을 모두 해제했을 때(0건) 안내 문구가 화면에 나오지 않습니다.")
        nan_metrics = [m.label for m in at.metric if "nan" in str(m.value).lower()]
        if nan_metrics:
            problems.append("0건일 때 지표에 nan이 표시됩니다: " + ", ".join(nan_metrics))

    os.environ.pop("SALES_DATA", None)
    return problems


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    if len(sys.argv) > 1:
        app_path = Path(sys.argv[1]).resolve()
    else:
        edited = edited_file_from_hook()
        if edited is not None and Path(edited).name != "app.py":
            return 0  # app.py가 아닌 파일을 고친 경우: 점검하지 않음
        app_path = HERE / "app.py"

    problems = check_app(app_path)
    if problems:
        print("[0건 점검 실패] " + app_path.name, file=sys.stderr)
        for p in problems:
            print(" - " + p, file=sys.stderr)
        print("데이터가 0건일 때 빨간 에러 대신 안내 문구(st.info 등)를 보여 주고 st.stop()으로 멈추도록 고쳐 주세요.", file=sys.stderr)
        return 2

    print("[0건 점검 통과] " + app_path.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
