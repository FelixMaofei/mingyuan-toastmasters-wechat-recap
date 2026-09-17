# Super AI Lab 例会复盘推文 Skill

从逐字稿、会单、角色名单、用户纠正和现场照片，整理真实、温暖的头马例会公众号复盘。默认按实际时间线写作，支持源仔观察口吻、照片整理、事实核对和本地交付。

## 安装提示词

请从 https://github.com/FelixMaofei/mingyuan-toastmasters-wechat-recap 安装仓库根目录的 Skill，名称为 mingyuan-toastmasters-wechat-recap，安装到当前工具支持的 Skills 目录；若已安装同源版本则更新，并确认安装成功。

## 使用

安装后告诉 AI：“用 mingyuan-toastmasters-wechat-recap，根据这些逐字稿、会单和照片写本期例会复盘推文。”

- 初始化文稿目录脚本使用 Python 3。
- 照片清单和联系表脚本需要 Pillow：`python3 -m pip install Pillow`。
- 脚本路径相对于本 Skill 安装目录。
- 请提供本期真实资料和需要的宣传尾图；仓库不包含会员资料、会议照片或宣传图片。
- 俱乐部默认名称为 Super AI Lab，历史名称和其他俱乐部请在任务中指定。
- 公众号排版、草稿投递依赖另行安装的相应 Skill；本 Skill 不自动发布或群发。
