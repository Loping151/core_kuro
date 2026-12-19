<p align="center">
  <a href="https://github.com/Loping151/core_kuro"><img src="./ICON.png" width="256" height="256" alt="core_kuro"></a>
</p>
<h1 align="center">core_kuro</h1>

鸣潮、战双插件共用的库洛公共插件，提供库洛相关请求、账号绑定、网页页面，以及账号、订阅、活跃记录、体力记录等数据表。本插件没有指令和前缀，指令见各插件帮助。

## 安装

```shell
cd gsuid_core/gsuid_core/plugins
git clone https://github.com/Loping151/core_kuro.git
```

从旧版 XutheringWavesUID 升级时会自动安装一次，成功后通知主人并重启核心；失败时按上面的命令手动安装。

| 插件 | 依赖 |
| --- | --- |
| [XutheringWavesUID](https://github.com/Loping151/XutheringWavesUID)、[PGRUID](https://github.com/Loping151/PGRUID)、[RoverSign](https://github.com/Loping151/RoverSign)、[RoverReminder](https://github.com/Loping151/RoverReminder) | core_kuro |
| [XWUIDCollection](https://github.com/Loping151/XWUIDCollection) | XutheringWavesUID |
| [ScoreEcho](https://github.com/Loping151/ScoreEcho)、[TodayEcho](https://github.com/Loping151/TodayEcho) | 可选 XutheringWavesUID |

## 配置

网页控制台 → 插件配置 → core_kuro，数据目录为 `data/core_kuro/`。

| 文件 | 用途 |
| --- | --- |
| `config.json` | 页面地址、二维码、转发、腾讯文档跳转、请求代理、验证服务、UID 隐藏、活跃天数 |
| `show_config.json` | 页面模板路径与上传设置 |
| `show/` | 自定义页面模板 |

页面地址留空时使用核心地址；用自己的域名反代核心时，填写外部地址并开启「强制为自己的域名」，使用外置服务时关闭。

首次启动会从 `data/XutheringWavesUID/` 复制共用配置和页面模板，旧文件保留，之后直接修改 core_kuro 的配置即可。
