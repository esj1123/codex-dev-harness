# codex-dev-harness

AI에게 일을 맡길 때 참고하는 **작업 파이프라인 레퍼런스**입니다. 특정 프로젝트에
속하지 않으며, 다른 프로젝트의 상태나 기록을 담지 않습니다. 다른 프로젝트에서는
필요한 단계만 참고하고, 그 프로젝트의 규칙을 우선합니다.

## 작업 파이프라인

| 단계 | 하는 일 | 참고할 곳 |
|---|---|---|
| 1. 요청 정리 | 원하는 결과, 범위, 건드리지 말 것을 정한다 | [작업 요청 구성](docs/PROMPT_PATTERNS.md#basic-task-contract-structure) |
| 2. 확인 | 고치기 전에 자료와 현재 상태를 읽기만 한다 | [조사와 검토](docs/PROMPT_PATTERNS.md#pattern-review-only-task) |
| 3. 작업 | 정한 범위 안에서 문서, 도면, 코드를 만든다 | 아래 [작업 종류별 안내](#작업-종류별-안내) |
| 4. 검사 | 바뀐 부분에 맞는 검사를 하고, 안 한 검사는 안 했다고 적는다 | [결과별 기본 검사](docs/PROMPT_PATTERNS.md#choose-the-requested-result) |
| 5. 독립 검토 | 위험이 큰 변경은 만든 사람이 아닌 쪽이 원자료와 대조한다 | [검토 요청 양식](prompts/task_contract/critic_review.md) |
| 6. 승인과 반영 | 삭제, 외부 전송, 커밋, 배포는 각각 승인받고 한다 | [안전 순서](docs/SAFETY_POLICY.md#required-order), [사람 승인](docs/HUMAN_APPROVALS.md) |
| 7. 마무리 | 결과, 검사한 것, 남은 결정을 짧게 알린다 | [마무리 보고 양식](prompts/task_contract/verification_closeout.md) |

간단한 질문이나 작은 수정은 필요한 단계만 거칩니다. 모든 단계와 양식을 채울
필요는 없습니다.

다음 단계로 넘어가는 조건, 실패했을 때 돌아갈 단계, 처음부터 끝까지 이어지는
예시는 [Work pipeline](docs/PIPELINE.md)에 있습니다.

## 작업 종류별 안내

| 원하는 결과 | 참고할 곳 |
|---|---|
| 설명, 조사, 비교, 검토 | [Inspection and review](docs/PROMPT_PATTERNS.md#pattern-review-only-task) |
| 기존 양식의 문서 작성과 수정 | [Document work](docs/PROMPT_PATTERNS.md#pattern-documentation-only-task) |
| 설계서, 계산서 등 기술 문서 | [Engineering documents](docs/workflows/harness-engineering-documents/SKILL.md) |
| 편집 가능한 기술 도면 | [Engineering diagrams](docs/workflows/harness-engineering-diagrams/SKILL.md) |
| 기술 적합성, 근거, 변경 영향 검토 | [Engineering review](docs/workflows/harness-engineering-review/SKILL.md) |
| 코드와 자동화 변경 | [Implementation](docs/PROMPT_PATTERNS.md#pattern-implementation-task) |
| 새 프로젝트 시작 | [Local usage and rendering](docs/LOCAL_USAGE.md#applying-to-a-new-target-project) |

요청할 때는 이렇게 말하면 됩니다.

```text
CODEX HARNESS의 도면 안내를 참고해서 이 구성도를 고쳐 줘.
CODEX HARNESS의 파이프라인 순서대로 이 프로그램을 수정해 줘.
```

기술 문서, 도면, 검토 안내는 개인용 스킬로도 설치할 수 있습니다. 방법은
[workflow selection and installation](docs/PROMPT_PATTERNS.md#optional-workflow-skills)에
있습니다.

---

The rest of this file is for maintaining the Harness repository itself. These
checks do not apply to a target project that only refers to the pipeline.

## Read Order

1. AGENTS.md
2. docs/AUTHORITY_MANIFEST.json
3. STATUS.md
4. docs/SAFETY_POLICY.md

Load the manifest's conditional groups only when needed:

- product scope: `PRODUCT.md`, `MVP.md` for initial product orientation or
  decisions about goals, scope, acceptance, capability selection, or adoption
- verification: `docs/VERIFICATION.md`, `docs/CI_POLICY.md`
- capability selection: `docs/CAPABILITY_IMPLEMENTATION_ROADMAP.md`
- handoff: `docs/AI_HANDOFF.md`

Conditional reading does not remove required checks; expand to original
evidence for gaps, contradictions, stale candidates, or new failures.

The manifest also lists bounded operational inputs used by specific tools.
Other unlisted documents are non-authoritative reference material.

## Repository Structure

| Role | Existing location and use |
|---|---|
| Product and maintenance authority | Root contracts and `docs/AUTHORITY_MANIFEST.json`; `STATUS.md` owns current sequencing |
| Work guidance | `docs/PIPELINE.md`, `docs/PROMPT_PATTERNS.md`, `docs/workflows/` and `prompts/task_contract/`; `docs/WORK_PACKAGE_GUIDE.md` only for parallel packages, recorded executions or requested measurement |
| Project initialization | `templates/`, `profiles/`, `examples/`, and `template.config.example.yml`; profiles describe technology environments |
| Execution and verification tools | `scripts/`, `scripts/gates/`, `tests/`, `evals/`, and `.github/workflows/` |
| Policies and current capability guidance | `docs/`; follow the existing manifest classifications and capability states |
| Evidence schemas | `audits/`; shape definitions only, not logging automation |
| Local task records | Ignored `local/`; never published or treated as current authority |

No downstream application code, PLC/device code, live target configuration,
secrets, or private raw input is included. Changes follow
[change control](docs/CHANGE_CONTROL.md) and [verification](docs/VERIFICATION.md).

## Read-Only Validation

Use the `Core` lane for the official `LOCAL_INTEGRATION (V2)` pytest scope. The
no-argument `Full` lane remains the compatible default over the same tests. Tier
meaning is defined only in `docs/VERIFICATION.md`:

- `python --version`
- `python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.lock`
- `python -m pip check`
- `powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -Lane Routine -PytestBaseTempRoot D:\Codex\_tmp`
- `powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -Lane Core -PytestBaseTempRoot D:\Codex\_tmp`
- extended regression: `powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -Lane Full -PytestBaseTempRoot D:\Codex\_tmp`

The wrapper runs the selected pytest lane, standalone eval without report flags,
the eight core quality gates, and the three profile dry-runs. Impact planning may
additionally require render or focused checks. On this Windows workspace, pass
the existing parent as shown. Keep the printed `Pytest basetemp:` path for
[run closeout](docs/VERIFICATION.md#windows-local-test-closeout); the wrapper
removes only verified run trees after all checks pass. Verification may write
runner-side temporary files, but it does not mutate tracked files, Git refs, or
remotes.

Python runtime and dependency reproducibility are documented in
`docs/PYTHON_RUNTIME_POLICY.md`; exact installs are hash-checked and restricted
to the approved binary wheels in `requirements-dev.lock`.

CI policy is documented in `docs/CI_POLICY.md`. The repository includes the
manual read-only `.github/workflows/local-verify.yml` Hosted Integration Verify
workflow. It uses `workflow_dispatch` with a required exact commit SHA and
`contents: read`. Here, read-only describes repository permissions and the
absence of tracked-file, ref, or remote mutation; normal runner filesystem
writes still occur. It performs no artifact upload. Push and workflow dispatch
remain separate approval-gated side effects.

CI remains approval-gated and is not a baseline runtime requirement. The
installed Hosted Integration Verify workflow is the baseline hosted
verification path. Broader triggers, required checks, durable
artifact distribution, release publication, and deployment remain separately
approval-gated.

## AI Readiness Scanner

`AI_Readiness_Scanner_v0` is a standalone local read-only scanner that reports
which purpose, AI rule, safety, verification and evidence documents it
recognizes in a repository. Run it from the repository root:

- `python scripts/ai_readiness_scanner.py .`
- `python scripts/ai_readiness_scanner.py --json .`

If bare `python.exe` is blocked in a Codex desktop Windows shell, use the
runtime selected by `scripts/run_local_verify.ps1`. The scanner is not wired
into `scripts/quality_gate.py`, writes no report files, runs no target scripts,
and does not authorize work. See
[scanner scope](docs/AI_READINESS_SCANNER_v0.md).

## Security

Report suspected vulnerabilities through the private process in
[`SECURITY.md`](SECURITY.md). Do not disclose vulnerability details in a public
issue.

## License

This repository is licensed under the [MIT License](LICENSE). That license
applies to the harness repository itself; a rendered or adapted downstream
project must select and record its own license.
