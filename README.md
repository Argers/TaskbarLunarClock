# TaskbarLunarClock · 任务栏农历时钟

Windows 10 / 11 绿色免安装小工具：在任务栏最左侧贴边显示 **时分秒 + 农历**、**阳历 + 星期**，背景全透明，直接透出系统任务栏原生渐变；不影响右下角原生时间、Wi-Fi、音量、电池图标。

![任务栏效果](docs/clock.png)

![内置右键菜单](docs/menu.png)

## 功能特性

- **贴左显示**：窗口左缘对齐屏幕 x=0，两行文字紧凑贴底，统一 Microsoft YaHei 11px 常规字体。
- **真正透明背景**：Win32 分层窗口 + `UpdateLayeredWindow(ULW_ALPHA)`，文字以预乘 alpha 绘制，无底色块、无采样色差。
- **内容**：第一行 `HH:mm:ss 农历XX月XX`，第二行 `yyyy/M/d dddd`；农历由系统自带 .NET `ChineseLunisolarCalendar` 计算，无需联网或第三方组件。
- **不打扰托盘**：不遮挡任何托盘图标，不弹出启动提示窗，登录后静默运行。
- **点击弹出系统日历**：左键点击左下角时间栏即可打开带农历的系统日历。
- **内置右键菜单**：开机自启开关完全集成在程序内，无需 .bat 或安装器。
- **单实例保护**：重复双击不会叠出两层文字。
- **纯绿色**：单文件 exe，不写系统目录、不需要管理员权限、不需要 Python 运行环境。

## 下载与使用

从 [Releases](../../releases) 下载 `TaskbarLunarClock-v1.0.0-portable.zip` 或单独的 `TaskbarLunarClock.exe`。

1. 把文件放到任意你希望长期保存的目录（建议不要放 `C:\Program Files` 等需要管理员权限的目录）。
2. 双击 `TaskbarLunarClock.exe`，左下角立即出现时间栏，无需重启。
3. 在左下角时间栏上**右键**，选择「设置开机启动」即可开启登录自启（写入当前用户的 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`，值为当前 exe 的完整路径）。

> 提示：请先确定好最终存放位置，再设置开机启动；若之后移动了文件夹，重新右键选一次「设置开机启动」更新路径即可。

## 内置右键菜单

| 菜单项 | 说明 |
|---|---|
| 设置开机启动 / 取消开机启动 | 按当前状态自动切换，已开启时带 `✓` 勾选；点击后弹窗确认 |
| 查看开机启动状态 | 显示是否已开启及记录的 exe 完整路径 |
| 打开系统日历 | 弹出带农历的系统日历（左键点击时间栏同样可以打开） |
| 退出程序 | 结束覆盖程序 |

目录内同时保留 `设置开机启动.bat`、`取消开机启动.bat`、`查看开机启动状态.bat` 作为可选快捷方式，对应命令行参数 `--install-autostart`、`--uninstall-autostart`、`--status`。

## 从源码构建

源码见 `taskbar_lunar_clock.pyw`（Python 3 + ctypes Win32/GDI，无第三方依赖）：

```bat
py -3 -m PyInstaller --onefile --noconsole --clean --name TaskbarLunarClock taskbar_lunar_clock.pyw
```

生成的 `dist\TaskbarLunarClock.exe` 即为绿色版单文件程序。

## 常见问题

- **杀毒软件误报**：PyInstaller 打包的单文件 exe 有时会被启发式扫描误报，可添加信任后使用；源码完全公开，可自行按上面命令构建核对。
- **日志**：首次运行后会在 exe 同目录生成 `taskbar_lunar_clock.log`；目录只读时会自动跳过写日志，不影响显示。
- **右下角时间重复**：这是系统原生时钟，属于正常显示；本工具只在左侧追加农历信息，不遮盖托盘。
- **开机没出现**：登录时通过 Run 键拉起，若目录被移动或删除会导致路径失效，重新运行「设置开机启动」即可。

## 版本

- **v1.0.0**：首个正式版，含全透明背景、贴左紧凑排版、内置右键菜单与单实例保护。
