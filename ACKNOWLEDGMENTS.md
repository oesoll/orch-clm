# Acknowledgments

## Context Language Models

[Rulin Shao and coauthors, *Context Language Models* (2026)](https://arxiv.org/abs/2609.37725) inspired the question we test: what reaches the next model call after a worker edits its own context? The authors also studied subagents and published a [research harness](https://github.com/facebookresearch/context-language-models) that supports copying a parent’s context.

The [paper](https://arxiv.org/abs/2609.37725) is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The authors’ **code** has a separate [CC BY-NC 4.0 license](https://github.com/facebookresearch/context-language-models/blob/main/LICENSE) and [third-party notices](https://github.com/facebookresearch/context-language-models/blob/main/NOTICE). We cite the research; this project does not distribute that code, the paper, or its figures. We do not implement Suffix Cache Reuse or reproduce the paper’s benchmarks.

```bibtex
@article{shao2026context,
  title   = {Context Language Models},
  author  = {Shao, Rulin and Shen, Shannon Zejiang and Yin, Junjie Oscar and Li, Yuetai and
             Wang, Minheng and Ivison, Hamish and Poovendran, Radha and Lambert, Nathan and
             Xiao, Teng and Lewis, Mike and Yih, Wen-tau and Zettlemoyer, Luke and Koh, Pang Wei},
  journal = {arXiv preprint arXiv:2609.37725},
  year    = {2026}
}
```

## Freehand

[Zezi Zeng and coauthors, *Freehand: The Bitter Lesson Comes to Agent Harnesses* (2026)](https://arxiv.org/abs/2612.02442) describe the runtime used here. [Microsoft Research’s Freehand](https://github.com/microsoft/FreeHand) supplies the agent loop, editable transcript, journal and native session fork. We use the separately installed [freehand-ai 0.1.5](https://pypi.org/project/freehand-ai/0.1.5/) package. See [third-party notices](THIRD_PARTY_NOTICES.md) for its software license.

```bibtex
@article{zeng2026freehand,
  title  = {Freehand: The Bitter Lesson Comes to Agent Harnesses},
  author = {Zeng, Zezi and Zhao, Yuke and Tian, Muzhao and Yang, Yifan and Dai, Qi and Liu, Bei and Qiu, Kai
            and Zhao, Xinyi and Tian, Yurun and Li, Ji and Zhuang, Bohan and Zhu, Jihua and Luo, Chong},
  journal = {arXiv preprint arXiv:2612.02442},
  year   = {2026}
}
```

## This experiment

We added a way to prepare a common starting session, select which conversation to inherit, search branch-local replies and count only calls after a fork. The [offline demonstration](demo.py) inspects scripted requests. The [field measurements](experiments/field.md) came from a separate local integration. See [implementation notes](experiments/provenance.md) for the differences.
