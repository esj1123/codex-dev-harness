# Work Pipeline

A standalone reference for taking one request from start to finish with an AI
worker. The target project's own rules come first. This page grants no approval
and requires no Harness tool, package, or record file.

## Pick Only The Steps You Need

| Request | Steps |
|---|---|
| Question, investigation, or review | 1, 2, 7 |
| Small, low-risk edit | 1, 2, 3, 4, 7 |
| Change that affects safety, permissions, stored data, external interfaces, or many files | 1 to 7 |

Step 6 applies whenever the next action needs approval, whatever the size. Step 5
also applies whenever the user or the project requires it.

## Steps

### 1. Define The Request

- **Do:** state the wanted result, the scope, what must not be touched, and what
  "done" looks like. Take facts from the request and existing files first.
- **Move on when:** you can say how the finished result will be recognized.
- **Otherwise:** ask only about a decision that would change the result.
- **Guide:** [basic structure](PROMPT_PATTERNS.md#basic-task-contract-structure),
  [detailed template](../prompts/task_contract/task_contract.md)

### 2. Inspect Without Changing

- **Do:** read the target, its rules, its sources, and any unfinished changes.
  For a defect, find the cause, not only the symptom. Before changing anything,
  state the expected change or use a dry run.
- **Move on when:** you know what will change and what else depends on it, and the
  expected change was checked against the request. A risky change also needs the
  approval in step 6 before the work starts.
- **Otherwise:** if the evidence contradicts the request, return to step 1. If a
  source is missing, name it and continue with the parts that do not need it.
- **Guide:** [inspection and review](PROMPT_PATTERNS.md#pattern-review-only-task)

### 3. Do The Work

- **Do:** make the smallest change that meets the whole request, in the existing
  files and format. Preserve originals and other people's changes.
- **Move on when:** every requested item is done or listed as not done.
- **Otherwise:** if the work needs a wider scope, stop that part and return to
  step 1.
- **Guide:** [documents](PROMPT_PATTERNS.md#pattern-documentation-only-task),
  [code](PROMPT_PATTERNS.md#pattern-implementation-task),
  [engineering documents](workflows/harness-engineering-documents/SKILL.md),
  [engineering diagrams](workflows/harness-engineering-diagrams/SKILL.md)

### 4. Check The Result

- **Do:** check what changed and what depends on it. Take expected values from the
  requirement or source, never from the new output.
- **Move on when:** required checks ran and passed on the final version.
- **Otherwise:** fix the cause in step 3 and rerun the affected checks. Do not
  lower the expectation to get a pass. Report an unrun check as `NOT RUN`.
- **Guide:** [checks by result](PROMPT_PATTERNS.md#choose-the-requested-result)

### 5. Get An Independent Review

- **Do:** have someone other than the author compare the actual change with the
  original request and sources. Give them those, not your conclusion.
- **Move on when:** each finding is fixed, or answered with evidence.
- **Otherwise:** return to step 3, then recheck the finding and what the fix
  affects. If no independent reviewer is available, say so; a self-check does not
  replace the review.
- **Guide:** [review template](../prompts/task_contract/critic_review.md),
  [engineering review](workflows/harness-engineering-review/SKILL.md)

### 6. Get Approval And Apply

- **Do:** ask before deleting, sending outside, committing, pushing, deploying,
  changing a database, or touching live equipment. Name the action and target.
- **Move on when:** the approved action finished and its result was observed.
- **Otherwise:** without approval, leave that action undone and say so. A refusal
  is final for that action; do not reach the same effect another way.
- **Guide:** [human approvals](HUMAN_APPROVALS.md),
  [required order](SAFETY_POLICY.md#required-order)

### 7. Close Out

- **Do:** report the result first, then what changed, what was checked, what was
  not, and any decision left for the user. Name leftover temporary files; delete
  them only where the project's rules or an approval allow it.
- **Done when:** each requested item is marked done, not done, or blocked, and
  the reader needs no other notes to use the result.
- **Guide:** [closeout template](../prompts/task_contract/verification_closeout.md)

## When Something Goes Wrong

| Situation | Go to |
|---|---|
| The request changed or turned out to mean something else | Step 1 |
| The same cause failed twice | Step 2; find the real cause before another attempt |
| A check failed or a review found a defect | Step 3, then the affected part of 4 and 5 |
| The result changed after it was checked or reviewed | Steps 4 and 5 for the changed part |
| One part is blocked | Finish the independent parts, then report the blocked one in step 7 |
| The run ended without a visible result | Step 4; recover the result before running it again |

## Worked Example

This is a synthetic example. The project, files, and results are invented.

**Request:** "The CSV export is missing the last order. Fix it."

1. **Define.** Result: every order appears in the export. Scope: the export
   function and its tests. Not requested: format changes or a commit.
2. **Inspect.** `export_orders` always removes the last row with
   `rows = rows[:-1]`. An existing test shows why: the reader can add one blank
   row at the end, and that row must not be exported. Expected change: one
   condition in this function and one new test.
3. **Work.** First attempt: delete the line that removes the last row.
4. **Check.** A new test with three orders passes. The existing blank-row test
   fails.
   - **Back to 3.** The test is right, so it stays. Remove the last row only when
     it is blank:

     ```python
     if rows and not any(rows[-1]):
         rows = rows[:-1]
     ```

   - **Check again.** The new test, the blank-row test, and an empty export pass.
5. **Review.** Not selected: one local function, with no stored data, permission,
   or interface change. The project does not require it.
6. **Approval.** The request did not include a commit, so nothing is committed.
7. **Close out.**

   > The export now includes the last order. It was always dropping the final row,
   > even when that row was a real order. It now drops it only when it is blank.
   > I added a test for this, and all export tests pass. I did not run the full
   > test suite. The change is not committed. Should I commit it?

If the same request had also changed the file format another system reads, step 5
would apply before step 6.
