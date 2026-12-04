# 部署到 lysvien/lysvien

1. 将压缩包内所有文件（注意包含隐藏目录 `.github/workflows/ocean.yml`）解压并推送到公开仓库 `lysvien/lysvien` 的 `main` 分支根目录。
2. 在仓库页面进入 **Settings → Actions → General → Workflow permissions**，选择 **Read and write permissions** 并保存。
3. 前往 **Actions → Drift Ocean**，点一次 **Run workflow** 验证渲染（也可以在这里手动选任意时段和天气即时试看）。

说明：
- 个人主页 `README.md` 只有纯净无字的呼吸水面；点击海面会进入 `BOTTLE.md` 查看岸边匿名漂流瓶，并可通过底部的「投瓶 · 打捞」或「续写 · 放流」参与。
- 所有留言都会经过纯文本净化（剥离 URL、Markdown 图片/链接、HTML/SVG 标签和 `@用户名`），不记录任何访客身份；处理完成后工作流会立即清空并删除对应的 Issue。
