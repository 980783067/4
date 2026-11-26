# 一键安装与环境检查

- `bash install.sh`：默认 full，尽可能补齐所有可自动安装的依赖。
- `bash install.sh --core`：核心 Python、Node、FFmpeg、Blender、Codex CLI、HDRI。
- `bash install.sh --check`：只读检查，不安装。
- `--no-brew`：不调用 Homebrew；如需要可提供 `MICROMAMBA_BIN`。
- Concat、Chrome、Elmer、OpenFOAM 以及 Codex 登录保留人工步骤。安装器不会绕过登录或许可，也不自动安装 Homebrew。
- 并发安装由目录锁阻止；异常中断后确认无安装进程再清除 .local/install.lock。现有 conda 环境不覆盖；若环境不完整，请自行修复或移走后重跑。
- `BLENDER_BIN`、`CONCAT_BIN`、`CHROME_BIN` 可覆盖默认发现路径。
- 安装器目前只支持 macOS，完整新机器安装及全部求解器组合尚未验收。Blender 3.6.23 是兼容现有场景 API 的旧版本，不是最新安全维护版。

# 科学依赖
以下是已有环境布局，安装命令为参考，干净机器尚未验收。先安装 micromamba，按需要逐个创建，不必全部安装。

```bash
E="$PWD/realism/science_engines/envs"
micromamba create -y -p "$E/ngspice" -c conda-forge ngspice
micromamba create -y -p "$E/lammps" -c conda-forge lammps=2024.08.29 python=3.11
micromamba create -y -p "$E/meep" -c conda-forge pymeep python=3.11
micromamba create -y -p "$E/fenicsx" -c conda-forge fenics-dolfinx mpich python=3.11
micromamba create -y -p "$E/paraview" -c conda-forge paraview python=3.11
python3 -m venv realism/science_engines/venv
realism/science_engines/venv/bin/pip install cantera numpy
```

Elmer 须按官方 ElmerCSC/elmerfem 文档安装/编译，并将安装路径配置为 envs/elmer，原始 BDF2 测试工况需在 elmer-build/fem/tests/heateq_bdf2 可用。ParaView 可能需要针对系统版本解决 ABI 兼容问题。

运行各模型的 --solve-only 检查实际可用性。原系统仅在 Intel Mac 上验证；Apple Silicon、Linux 和 Windows 未验证，资源监测依赖 macOS memory_pressure。

PBR 素材须自行下载并确认授权，Poly Haven 的 CC0 素材可按需使用；不捆绑素材。

## 高级物理仿真（独立入口）
```bash
A="$PWD/realism/advanced"
micromamba create -y -p "$A/envs/calculix" -c conda-forge calculix
python3 -m venv "$A/envs/taichi"
"$A/envs/taichi/bin/pip" install taichi numpy
"$A/envs/taichi/bin/python" "$A/taichi_test.py"
(cd "$A/tests/calculix" && "$A/envs/calculix/bin/ccx" -i bar)
```
CalculiX 的 bar.dat 需提取位移并与 1e6/210e9 对照，生成模板所需 report.json。
OpenFOAM v2406 自行安装，设置 OPENFOAM_BASHRC 指向发行版的 etc/bashrc 后运行 bash realism/advanced/openfoam_test.sh，再运行 python3 realism/advanced/openfoam_field.py。仅适用于对应规则网格基准。
Project Chrono 的 Python 接口尚未验证，不自动安装或调度。Blender 内置物理无需安装独立引擎；运行各验收脚本前需准备素材，参阅模板与 realism_lib.py。

V4.1自动调度可使用上述独立环境；OpenFOAM可设 OPENFOAM_BASHRC，macOS v2406挂载卷优先使用直接二进制。Blender物理依赖 realism/assets/hdri/studio_small_03_1k.hdr（从Poly Haven获取CC0 HDRI），安装后自行放置。

## V5.2 / 自主摄影 V4
主 Python 环境还需 scipy（requirements.txt 已列出）。Blender 内部使用其自带 bpy 与 NumPy。Codex 需支持图像输入、JSON schema 输出；未登录或视觉服务失败时摄影闸门会停止，不降低评分标准。试拍图会提交给 Codex。科学求解器仍按前述方式自行安装。正式视频需大量 CPU、磁盘与时间，目前主要验证环境为 Intel macOS。
