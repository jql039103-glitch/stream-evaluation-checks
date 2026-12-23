# Three checks for stream evaluation

A single-file Python 3.13 reference with synthetic data and no dependencies. Run the following commands.

    python checks.py
    python checks.py --demo > results.jsonl

The second command emits the event trace and counts, nine timing samples, two paired prediction sets and all 70 ordered binary streams. All inputs are generated here. There is no model download, private data or network call.

## 6. Checkpoint gaps

[Proposal](https://github.com/hanzoai/research/issues/6#issuecomment-7986797332) · run(), fixture(), exhaustive(), bench()

One source feeds a sum node and a downstream alarm (sum > 0). Immutable offsets start at one. Offsets 1, 3, 2, 3 carry +1, −3, +4, −3. Restore just before 2 arrives. A consumer that discards offsets at or below the maximum loses a first delivery and finishes at −2. A contiguous checkpoint plus the accepted offsets above it finishes at +2.

There are 12 distinct orders and four restart positions. The maximum rule gets 44/48 totals wrong and 32/48 alarm decisions wrong. The contiguous rule matches full recomputation at every prefix, including the contributing IDs. This weights permutations equally. It does not estimate production frequencies.

For timing, repeat the block with fresh IDs and restore once halfway. The median runtime of seven whole runs is divided by deliveries. A separate tracemalloc peak excludes prebuilt inputs. At 256 blocks, the oracle, maximum and contiguous totals are 512, −512 and 512. Timing varies by host. Sparse state can grow without bound behind a permanent gap. Assumes no offset reuse, corrections or loss of the checkpoint itself.

## 7. Retention at constant accuracy

[Proposal](https://github.com/hanzoai/research/issues/7#issuecomment-7986808528) · score(), trial()

Train on A=10, B=11 and C=12, then present D=13. Probe all four using a fixed read operation. Frozen lookup retains three of three previously correct answers. A FIFO store of capacity three loses A and learns D. Both end at 75% accuracy, but FIFO retains only 2/3. The per-ID report tracks correct-to-wrong and wrong-to-correct transitions separately.

The denominator is previously correct probes with an unchanged target version. Undefined rates are null. Revised targets count separately. Duplicates, missing predictions, mismatched IDs and silent label changes fail the evaluation. These are deterministic controls for testing the scorer. They measure no neural model transfer.

## 9. Class counts and local mixtures

[Proposal](https://github.com/hanzoai/research/issues/9#issuecomment-7986822098) · audit(), balanced()

| Source | Released sampler | Audit fields |
| --- | --- | --- |
| [NOTE, NeurIPS 2022](https://arxiv.org/abs/2208.05117) · [code](https://github.com/TaesikGong/NOTE/blob/a714a2a2a9406903ba787b0bc240a95dd0342de5/learner/dnn.py#L161-L215) · [MIT](https://github.com/TaesikGong/NOTE/blob/a714a2a2a9406903ba787b0bc240a95dd0342de5/LICENSE) | In mode 4, class indices are shuffled, assigned to as many chunks as classes using Dirichlet weights with a capacity check, and grouped in random class order within each chunk. A minimum chunk size is enforced. The sequence is trimmed. | Actual order after trimming, update interval, discarded examples, seed. |
| [RoTTA, CVPR 2023](https://arxiv.org/abs/2303.13899) · [code](https://github.com/BIT-DA/RoTTA/blob/67e34c900cdd355fc07e55edd4c577ea7b8ebcc9/core/data/ttasampler.py#L9-L54) · [MIT](https://github.com/BIT-DA/RoTTA/blob/67e34c900cdd355fc07e55edd4c577ea7b8ebcc9/LICENSE) | Domains are sorted and sampled separately. Each class is partitioned across slots by a Dirichlet draw. Class blocks are permuted within each slot. With no override, slot count is capped at 100. | Domain boundaries, slot count, input ordering, batch alignment. |

A shared concentration parameter cannot establish equal local mixing. Hold model and update timing fixed. Log actual example IDs and audit ordered labels offline. Do not expose labels to adaptation. Compare adjacent equal-label counts, longest runs, mixed complete batches and the discarded tail. Replay both methods on identical IDs in the same order before attributing a difference to the method.

Of the 70 ways to order four A and four B samples, 6 have zero mixed batches at batch size two, 48 have two, and 16 have four. Adjacent equal-label counts range from 0 through 6 of 7. This exhaustive synthetic control does not reproduce either paper's model results. The licenses above apply to upstream code. No weights, datasets or upstream implementations are redistributed.

## License

MIT License

Copyright (c) 2026 jieqiong

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
