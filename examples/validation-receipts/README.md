<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Copyright 2026 Jarrod Cobb (Atlas) -->
# Compare a runner validation with a local terminal

A Codex final message can describe tests. To compare actual executions, run a trusted validator in a separate step. This example records its exit code, the current Git commit, and SHA-256 digests of the command arguments and exact stdout bytes. Stderr stays in the terminal. The receipt omits raw arguments, stdout, paths and environment variables.

Use Python 3.8+ and Git. Check out the same revision in both terminals. Keep the helper and command configuration under trusted control. Use the same working directory relative to each checkout and equivalent tool versions. For exact comparison, choose a validator that emits a deterministic report. Timing fields, absolute paths and unordered output change the digest.

For a small repeatable check, save the following JSON as `check.json` in the project root. This example validates Git's tracked file listing. Replace it with your project's validation command to compare test results.

```json
["git", "ls-files", "--stage", "-z"]
```

In a workflow, follow the Codex job with a fresh job that checks out the revision you intend to validate and has the helper and configuration available. Capture and transfer the receipt as an artifact. Run trusted configuration only. A PR under review may change scripts or configuration.

```yaml
- name: Record validation
  shell: bash
  run: python3 examples/validation-receipts/receipt.py record check.json > runner.json
- uses: actions/upload-artifact@v4
  if: always()
  with:
    name: validation-receipt
    path: runner.json
```

Download the artifact. From the equivalent checkout in the second terminal, run:

```sh
python3 examples/validation-receipts/receipt.py record check.json > notebook.json
python3 examples/validation-receipts/receipt.py compare runner.json notebook.json
```

A successful comparison establishes agreement on the recorded fields. The commit identifies HEAD. Uncommitted files, runtime identity and dependencies are outside that identifier. Unsigned receipts can be copied or fabricated. Independent execution and receipt provenance depend on how you obtain each file. The validator determines the scope of any claim about correctness.

A failed child process still emits a receipt and the recorder exits unsuccessfully. A command that cannot start produces no receipt. Compare returns success only for two valid matching receipts with successful exits. It never runs a command from a receipt.
