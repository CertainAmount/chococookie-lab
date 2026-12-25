# 열 편을 열어 명령을 돌려 본 기록 (2026-12-25)

환경: Ubuntu 22.04.3, GNU coreutils 8.32, vim.tiny 8.2, Python 3.11, langgraph 1.3.6, langchain 1.7.1, langchain-openai 1.8.11. AI agent 코드는 모델을 부르기 전 단계까지만 돌렸다.

| 글 | 글이 안내하는 것 | 돌려 본 결과 | 맞는 것 |
|---|---|---|---|
| npm 설치 | `setup_18.x` 스크립트로 Node 18 설치 | Node 18은 2025년 4월에 지원이 끝났다 | 지원 중인 LTS |
| 심볼릭 링크 삭제 | `rm -f 링크/`를 치면 원본 폴더의 내용이 지워진다 | `디렉터리입니다` 오류만 나고 링크도 원본도 그대로다. `rm -rf 링크/`로 치면 링크와 폴더는 남고 폴더 안의 파일이 모두 지워진다 | 링크를 지우려면 끝의 `/`를 빼고 `rm 링크`. `rm -rf 링크/`는 치지 않는다 |
| vi 복사·붙여넣기 | `3y`로 세 줄 복사 | 아무것도 복사되지 않는다 | `3yy` |
| AI agent 만들기 | `create_react_agent(model, tools, system_message)` | `TypeError: create_react_agent() takes 2 positional arguments but 3 were given` | `prompt=`로 넘기거나 새 이름 `create_agent`를 쓴다 |
| 메모리 사용량 | `sudo pip3 install ps_mem` | Ubuntu 24.04의 파이썬 패키지에는 시스템에 pip으로 설치하는 것을 막는 `EXTERNALLY-MANAGED` 파일이 들어 있다(패키지 파일 목록으로 확인, 직접 설치해 보지는 않음) | 가상환경이나 pipx |
| sudoers 추가 | `/etc/sudoers.d`의 파일 이름은 상관없다 | `man sudoers`: 이름이 `~`로 끝나거나 점(`.`)이 들어간 파일은 건너뛴다 | 점이 없는 이름 |
| nano 명령어 | 설정 파일을 `~.bashrc`로 적음 | 빗금이 빠진 오타 | `~/.bashrc` |

로컬 LLM 비교, Claude Fable 5 접근 중단, 클로드 설치 글은 명령을 돌려 보지 않았다.
