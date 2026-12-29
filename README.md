<div align="center">
  <img src="guard.png" width="84" alt="紫色盾牌与额度仪表盘">
  <h1>Codex Quota Guard</h1>
  <p><strong>额度守卫 · 给下一次提问留点额度。</strong></p>
  <p>为长任务单独设置五小时保留线，或用一条周保留线保护所有接入的会话。</p>
  <p><kbd>Windows</kbd>　<kbd>Python 3.10–3.13</kbd>　<kbd>PySide6</kbd>　<kbd>MIT</kbd></p>
  <p><a href="#demo">体验演示</a> · <a href="#setup">接入 Codex</a> · <a href="#disable">一键关闭</a> · <a href="#limits">工作原理</a> · <a href="#faq">常见问题</a></p>
</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/dark.png">
  <img src="docs/preview.png" alt="额度守卫演示面板。周保留线为 20%，所选会话的五小时额度上次检查剩余 68%。" width="100%">
</picture>

<div align="center">
  <sub>截图使用模拟数据　·　<a href="docs/preview.png">浅色</a>　/　<a href="docs/dark.png">深色</a>　/　<a href="docs/empty.png">未选择会话</a>　/　<a href="docs/paused.png">触发暂停</a>　/　<a href="docs/all-off.png">全部关闭</a></sub>
</div>

## 两条保留线，各管一件事

假设你让 Codex 跑一项耗时的重构，还想留些额度看结果、问问题。选中重构会话，把五小时保留线设为 **25%**。当检查发现剩余额度降到 25% 或更低，守卫就会请求暂停这个会话。其他会话仍可继续，除非也触发了自己的限制或周限制。

| | 五小时限制 | 周限制 |
| :--- | :--- | :--- |
| **作用范围** | 你手动开启的单个会话 | 使用同一份守卫脚本的全部会话，含新会话和普通问答 |
| **初次使用** | 默认关闭，预填 15% | 默认关闭，预填 20% |
| **适合场景** | 给接下来的问答留出空间 | 给本周后续工作预留额度 |
| **调整位置** | 选中会话，修改后点「保存修改」 | 面板顶部，无需选中会话 |

两条线都接受 **0–100 的整数**，表示希望保留的比例。进度条显示上次检查时的剩余额度，紫色刻度标记保留线。

<a id="disable"></a>
## 一键关闭全部限制

点面板右下角的 **「关闭全部限制」**，即可同时关闭周限制和所有会话的五小时限制。无需先选中会话。即使搜索结果为空，筛选外和已归档的会话也在关闭范围内。

所有开关都**单击生效，无需二次确认**。关闭后会保留上次保存的百分比。若有部分限制未能关闭，面板底部会显示剩余数量，可再次点击重试。

<details>
<summary>查看全部关闭后的面板</summary>

![演示中的周限制和三个会话限制已关闭，原保留线数值仍在](docs/all-off.png)

</details>

> [!TIP]
> **关闭窗口后，保护仍会生效。** 如果只想恢复普通问答，又要保留长任务的五小时限制，点击顶部的「关闭周限制」即可。

<a id="demo"></a>
## 先用模拟数据试一试

在 Windows 上安装 Python 3.10–3.13，下载并解压项目源码，在项目目录打开 PowerShell。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py --demo
~~~

演示模式无需安装 Node.js 或登录 Codex。会话和额度都在内存中模拟，不读本机对话记录，关闭即清空。可试着切换深色模式、调整保留线，或选中琥珀色的暂停行。

<a id="setup"></a>
## 接入 Codex

在演示环境的基础上，准备好 **Node.js 18+** 和已登录的 Windows 版 Codex 桌面端。将工具放在你信任、可写的独立目录中。以下命令都在工具目录执行。

### 1 · 生成本机配置

把示例路径替换为你希望保护的工作区。

~~~powershell
npm ci --ignore-scripts
.\.venv\Scripts\python.exe configure.py "D:\Projects\Example"
~~~

生成器在工具目录创建 `workspace.txt` 和 `hooks.local.json`，不会直接修改 Codex 配置。

### 2 · 核对并接入钩子

1. 打开 `hooks.local.json`，核对 Node 和 [guard.mjs](guard.mjs) 的路径。
2. 在**目标工作区**的 `.codex` 目录中配置 `hooks.json`。若文件不存在，复制生成的配置并重命名即可。若已有配置，先备份，再将三个事件的条目追加到对应数组，保留其他钩子。
3. 在 Codex 设置中检查并信任这三个项目钩子，重新打开会话。

### 3 · 验证一次保护

~~~powershell
.\.venv\Scripts\python.exe app.py
~~~

选择一个测试会话，开启五小时限制。在该会话中提交消息，检查面板上的「上次检查」是否更新。需要验证拦截时，可把**这个测试会话**的保留线临时设为 100%，验证后关闭或调回。请保持周限制关闭，避免影响其他工作。

<a id="limits"></a>
## 保护在什么时候生效？

| 检查时机 | 到达保留线后 |
| :--- | :--- |
| 提交消息 · `UserPromptSubmit` | 请求停止本轮 |
| 调用工具前 · `PreToolUse` | 拒绝本次工具调用 |
| 调用工具后 · `PostToolUse` | 请求停止后续操作 |

守卫通过 [Peras CLI](https://www.npmjs.com/package/peras-cli) 读取本机 Codex 提供的五小时和七天额度。两条限制共用一次查询。没有适用的限制时会直接放行。面板每四秒刷新本地快照，不持续向服务端查询。

> [!NOTE]
> 每个会话在**下次触发钩子**时执行检查。已启动的进程和正在进行的推理不会被强制终止。读数缺失或过期时，守卫会按启用的规则请求暂停。钩子未获信任、超时、执行失败或额度更新延迟，都可能让实际用量超过预期。

<a id="faq"></a>
## 常见问题

<details>
<summary><strong>什么时候可以继续？</strong></summary>

当启用的各项额度都恢复到保留线以上，下次检查就会放行。也可以在面板里调低保留线或关闭相应限制。已结束的任务需要自行重新发起。

</details>

<details>
<summary><strong>为什么列表为空，或者一直显示「等待检查」？</strong></summary>

面板只显示所选工作区及其子目录内未归档的用户会话。确认工作区路径，点击「刷新列表」。若会话可见却没有检查记录，检查钩子路径和信任状态，再重新打开会话。Codex 数据库结构、CLI 安装位置或依赖接口变化也可能影响兼容性。

</details>

<details>
<summary><strong>本机会保存什么？如何安全地反馈问题？</strong></summary>

面板只读本地会话索引。`state/` 包含会话标识、开关、保留线和检查结果。不要上传这个目录、真实对话截图、`workspace.txt`、`hooks.local.json` 或包含个人路径的日志。提交界面问题时，建议用 `--demo` 复现并截图。

</details>

<details>
<summary><strong>如何停用或卸载？</strong></summary>

先在 Codex 中禁用或移除本工具对应的三个钩子，保留其他配置。需要迁移时，单独备份 `state/`。移动工具目录后请重新生成并核对钩子路径。

</details>

<details>
<summary><strong>如何测试或打包 Windows EXE？</strong></summary>

[界面](ui.py) 和 [主题绘制](visuals.py) 使用 Qt for Python。[本机数据源](core.py) 和 [演示数据源](demo.py) 独立，复用同一套[额度快照](model.py)。图标由 [make_icon.py](make_icon.py) 生成。

~~~powershell
node test.mjs
.\.venv\Scripts\python.exe test_panel.py --preview
.\.venv\Scripts\python.exe -m pip install PyInstaller==6.16.0
.\.venv\Scripts\python.exe -m PyInstaller --clean --onefile --windowed --name CodexQuotaGuard --icon guard.ico --add-data "guard.png:." app.py
~~~

测试使用模拟数据及临时目录。将 `dist` 中的 EXE 放到工具目录，与 `guard.mjs`、`workspace.txt` 和 `node_modules` 同级。打包只包含桌面面板，真实检查仍需要外部 Node.js 钩子。

</details>

---

[MIT License](LICENSE) · 非官方社区项目，与 OpenAI 无隶属关系。依赖项沿用各自的许可证。
