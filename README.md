# Habitat 3.0 安装说明

> 仓库说明：本 Git 仓库只跟踪自研源码（`scripts/` 及后续自研代码）、设计文档（`docs/`）与本说明；
> `data/`（约 13 GB 数据集）和第三方 `habitat-lab/` 源码不入库（见 `.gitignore`）。

安装日期：2026-12-15

## 组件版本

- conda 环境：`habitat3`（位于 `/home2/jiaodian/anaconda3/envs/habitat3`，Python 3.9）
- habitat-sim `0.3.0`（headless + Bullet，`py3.9_headless_bullet_linux` 预编译包）
- habitat-lab `0.3.0`（源码位于 `habitat-lab/`，editable 安装）
- habitat-baselines `0.3.0`（editable 安装）
- PyTorch `2.4.1+cu121`、torchvision `0.19.1`、numpy `1.23.5`
- GPU：3 × NVIDIA RTX A6000 48GB（headless EGL 渲染已验证可用，设备 0）

## 目录结构

```
/home2/jiaodian/Habitat/
├── habitat-lab/           # habitat-lab v0.3.0 源码（内含 data -> ../data 软链接）
├── data/                  # 数据集根目录（所有配置中的 data/ 路径）
│   ├── scene_datasets/hssd-hab/     # HSSD 完整场景集（211 场景，12GB）
│   ├── scene_datasets/habitat-test-scenes/
│   ├── datasets/hssd/rearrange/     # hab3 社交重排 episodes（train/val + checkpoint）
│   ├── datasets/replica_cad/rearrange/  # Habitat 2.0 rearrange v1 episodes
│   ├── datasets/rearrange_pick/     # Pick 任务 episodes
│   ├── datasets/pointnav/habitat-test-scenes/
│   ├── hab3_bench_assets/           # Habitat 3.0 基准资产与 episode_datasets
│   ├── humanoids/humanoid_data/     # 人形资产（KinematicHumanoid）
│   ├── robots/hab_spot_arm/         # Spot 机器人 URDF/网格
│   ├── robots/hab_fetch/            # Fetch 机器人
│   ├── objects/ycb/                 # YCB 物体
│   ├── objects/example_objects/
│   ├── replica_cad/                 # ReplicaCAD 场景
│   └── versioned_data/              # 各数据集的实体目录（data/ 下为软链接）
└── scripts/               # 本次使用的下载脚本（可删除）
```

## 使用方式

```bash
source /home2/jiaodian/anaconda3/etc/profile.d/conda.sh
conda activate habitat3
cd /home2/jiaodian/Habitat/habitat-lab   # 或 /home2/jiaodian/Habitat，两处均有 data/
```

运行 Habitat 2.0 Pick 示例（已验证通过）：

```bash
python examples/example.py
```

加载 Habitat 3.0 社交导航配置（已验证 reset/step 通过）：

```python
from habitat.config.default import get_config
from habitat.utils.env_utils import make_env_fn
from habitat.core.environments import get_env_class

config = get_config(
    "benchmark/multi_agent/hssd_spot_human_social_nav.yaml",
    ["habitat.dataset.split=val", "habitat.simulator.concur_render=False"],
)
env = make_env_fn(env_class=get_env_class(config.habitat.env_task), config=config)
obs = env.reset()
obs, reward, done, info = env.step(env.action_space.sample())
```

Habitat 3.0 基准测试：`scripts/hab3_bench/bench_runner.sh`（位于 `habitat-lab/` 仓库内），或使用
`habitat-baselines/config/social_rearrange/pop_play.yaml` 配合 `python -m habitat_baselines.run`。

## 镜像源说明

- conda-forge / defaults：清华 TUNA
- PyPI：清华 TUNA
- aihabitat conda channel：`conda.anaconda.org/aihabitat`（TUNA/USTC/BFSU 未镜像）
- habitat-lab 源码：`codeload.github.com` tarball（github git 协议本机不通）
- HuggingFace 数据集：`hf-mirror.net`（大批量 LFS batch API + 直连 CDN），部分小数据集经 `hf-mirror.com`
- 注意：`habitat3` 环境自带的 conda-forge curl 8.8 在访问 hf-mirror 时会 TLS 卡住，如需手动下载请用
  `/home2/jiaodian/anaconda3/bin/curl`（base 环境 curl 8.7）。
