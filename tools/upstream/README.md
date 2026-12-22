# 跟随原作者更新

感谢 [nolan2628/ZVE10-Plugin](https://github.com/nolan2628/ZVE10-Plugin) 及其所有贡献者。Photo Studio 是原项目的 GPLv3 Fork，不另建长期开发分支，也不向原项目提交 PR。

## 分支原则

- `nolan2628/ZVE10-Plugin:main` 是上游源头，原作者每次提交都可按 Git 历史合入。
- `qinshaol/ZVE10-Plugin:main` 保持原版；如需更新原版镜像，可在 GitHub 单独处理 Fork 同步，不将定制代码合入 main。
- `qinshaol/ZVE10-Plugin:feature/photo-studio` 是唯一自定义开发分支。上游改动以 merge 合入，保留上游提交历史、作者署名及自定义功能；不使用强推、覆盖或重置来追赶上游。

当前基线：`c45a18773108819836d9494c8ced6bd5c639a715`。2026-12-22 检查时上游与 Fork main 相同，且该提交已包含于自定义分支。以后请以实际 Git 记录为准。

## 开发者更新方式

在完整的 Fork 工作副本中（非浅克隆），切换到自定义分支：

```bash
git switch feature/photo-studio
git pull --ff-only origin feature/photo-studio
bash tools/upstream/sync.sh check
```

如果有更新，确认要合入并审阅来自上游的代码后执行：

```bash
bash tools/upstream/sync.sh merge
```

脚本只允许在自定义分支运行。合并前要求工作区干净且 HEAD 与 Fork 已发布的开发分支一致。仅拉取上游 main 的 Git 对象，不修改 main；尝试无提交合并，冲突时停止并尝试回滚。拍摄助手、构图与 Live 标记的宿主回归测试通过后，保留待审阅的合并工作区。脚本不会自动提交、推送、编译或安装相机插件。

检查待合并差异和潜在兼容性变化：

```bash
git diff --cached
git status
```

在确认合并兼容、完整性及测试结果后，由开发者提交并推到自己的 Fork：

```bash
git commit
git push origin HEAD:refs/heads/feature/photo-studio
```

如不接受合并，使用 `git merge --abort`。有冲突或测试脚本自身发生改变时，人工审查并解决后重新验证，不能用覆盖逻辑绕过验证。相机接口、UI、编译选项、ABI 和固件适配仍要按上游 AGENTS.md 与安装技能单独进行验证；宿主测试不是相机安全认证。

开发者可以运行 `bash tools/upstream/test_sync.sh` 验证同步流程。该测试创建临时模拟仓库，不访问网络或修改真实 Fork。

该流程是源码维护机制，与使用相机时是否需要电脑无关。不会恢复已取消的无线传输优化与预拍缓存。没有自动定时同步，也不会自动更新相机固件或机内插件。
