# YB远程

基于 [RustDesk](https://github.com/rustdesk/rustdesk)（AGPL-3.0）改造的自用远程桌面工具，仅构建 Windows x64。

## 改了什么

| 项目 | 内容 |
| --- | --- |
| 显示名 | 界面文字、exe 文件属性显示为“YB远程” |
| 内部名 | `YBRemote`（安装目录、Windows 服务名、配置目录） |
| 图标 | 卡通桥（`yb/icon.svg`，已生成各尺寸 png/ico） |
| 服务器 | 构建时由 `YB_SERVER` / `YB_KEY` 写入，客户端装好即连自建服务器 |
| 更新检查 | 内部名不是 RustDesk 时自动关闭官方更新检查 |

所有改动由 `yb/apply_branding.py` 完成，便于以后合并上游更新后重新执行。

## 1. 部署服务器

在一台有公网 IP 的 Linux 云主机上：

```bash
sudo bash yb/server/install.sh
```

结束时会打印 **服务器地址** 和 **公钥**。在云服务商安全组放行 TCP 21115-21119、UDP 21116。

## 2. 构建 Windows 安装包

1. 仓库 Settings → Secrets and variables → Actions，新建 `YB_SERVER`、`YB_KEY` 两个 secret。
2. Actions 页面启用工作流，运行 **YB远程 Windows 构建**（约 40-60 分钟）。
3. 在 Releases 的 `yb-latest` 下载 `YBRemote-<版本>-x64.exe`。

## 3. 使用

- 双击 exe 可直接运行；在软件内点“安装”可装为系统服务，开机自启、支持无人值守。
- 被控端报出 ID 和密码，控制端输入即可连接。
- exe 未做代码签名，首次运行 Windows 可能提示“未知发布者”，选择“仍要运行”。
