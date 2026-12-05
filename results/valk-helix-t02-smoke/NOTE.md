# Original V3 smoke · ADR-0005 offline extraction

Valkyrie run `8c592991-d37c-47d5-b5c7-79f30beb1a24` used dataset `0.1.0` (`d9da2a6`) and `deepseek-ai/DeepSeek-V4.1-Flash`. Both of the two manifest cells were present with matching task, model and condition. The original runner recorded both as `invalid_output` and accepted zero submissions. There were zero infrastructure failures in the two rows.

| Saved response | Parses under the proposed rule | Extraction |
| --- | --- | --- |
| `pilot_helix_001_t02` · B | Yes | `fenced` |
| `pilot_helix_001_t02` · C | Yes | `fenced` |

The downloaded raw files and manifests were byte-identical after the check. Luc reported a byte-identical grading replay of the original invalid rows. This takeover performed the extraction check only. Correctness scoring and grading replay for calibration await the frozen ADR-0005 and Layla’s calibration rerun.
