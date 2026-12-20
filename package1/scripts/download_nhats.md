# NHATS 公共使用数据获取步骤（需人工注册）

当前环境无法直接访问 nhats.org（连接超时），且 NHATS 公共使用文件要求注册账号后下载。

1. 在可访问 NHATS 的网络中打开 <https://nhats.org/researcher/data-access/public-use-files>。
2. 创建免费研究账号（需填写姓名、单位、研究用途并同意使用条款）。
3. 登录后下载所需的轮次文件（建议至少 Round 1 基线和最新轮次；SAS 或 Stata 格式均可）。
4. 将下载的压缩包放入：
   `data/homecare/package1_raw/nhats/`
5. 下载完成后运行校验并更新 `source_registry.csv` 中的版本、访问日期和状态：
   `sha256sum data/homecare/package1_raw/nhats/* > data/homecare/package1_raw/nhats/SHA256SUMS.txt`

注意：
- 不得将 NHATS 原始数据重新分发到公开仓库；
- 敏感数据（如 NSOC 详细人口学、PGS）或受限数据（地理位置、CMS 链接）需额外申请，不属于本包必需；
- 本包只需 NHATS 中行动能力、认知能力、ADL/IADL 困难与辅助需求等字段，用于人物功能约束。
