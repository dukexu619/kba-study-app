# 部署到 Streamlit Community Cloud（免费）

这个文件夹就是要上传到 GitHub 的全部内容。网页运行在 Streamlit Cloud 上，参与者的数据存到你的一个**私有** GitHub 仓库里
（Streamlit Cloud 自己的硬盘在应用重启时会被清空，所以不能把数据只存在那里）。

## 1. 建两个私有 GitHub 仓库
- `kba-study-app`：放这个文件夹里的代码。
- `kba-study-data`：放参与者数据。创建时**勾选 "Add a README file"**（仓库不能是空的）。

两个都选 **Private**。

## 2. 上传代码
打开 `kba-study-app` 仓库 → "uploading an existing file" → 把本文件夹（`streamlit_deploy`）**里面的所有内容**拖进去
（`kba`、`data`、`configs`、`user_study`、`.streamlit` 文件夹，以及 `requirements.txt`、`.gitignore`）→ Commit changes。
上传后仓库根目录应该直接看到 `requirements.txt` 和 `user_study/`，不要多一层 `streamlit_deploy/`。

## 3. 生成一个只能写数据仓库的令牌（token）
GitHub 右上角头像 → Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → Generate new token：
- Expiration：90 days
- Repository access：Only select repositories → 只选 `kba-study-data`
- Permissions → Repository permissions → **Contents：Read and write**
生成后复制令牌（以 `github_pat_` 开头）。**令牌只粘贴到下一步的 Streamlit Secrets 里，不要发给任何人。**

## 4. 在 Streamlit Cloud 上部署
1. 打开 https://share.streamlit.io ，用 GitHub 账号登录，按提示授权访问私有仓库。
2. Create app → 从 GitHub 部署：Repository 选 `kba-study-app`，Branch `main`，Main file path 填 `user_study/app.py`。
   App URL 可以自定义一个好记的名字。
3. 点 **Advanced settings**，Python 版本选 3.12，在 **Secrets** 里粘贴（把用户名和令牌换成你的）：
   ```toml
   DATA_REPO = "你的GitHub用户名/kba-study-data"
   GITHUB_TOKEN = "github_pat_粘贴你的令牌"
   ACCESS_CODE = "893EKT"
   LINK_SECRET = "731f68c1ea82a96f70b0a85e900fc552"
   ```
4. Deploy，等一两分钟。
5. 部署好后：应用右下角 Manage app → Settings → **Sharing** → 选 "This app is public and searchable" → Save。
   从私有仓库部署的应用默认只有你能看，这一步不改，参与者打不开。

## 5. 试测
- 用手机打开 `https://你的应用网址/?pilot=1`，填昵称和访问码 `893EKT`，完整做一遍（编号从 900 起，分析时自动排除）。
- 做完后去 `kba-study-data` 仓库看，应该出现 `P900.jsonl`、`tasks/`、`nicknames/`、`ids/`。

## 6. 发给参与者
发两样东西：**应用网址**（不带 `?pilot=1`）和**访问码 `893EKT`**。参与者自己选语言、填昵称，系统自动分配编号 1、2、3……

注意：应用连续 12 小时没人访问会休眠。参与者如果看到 "This app has gone to sleep"，点按钮唤醒，等一分钟即可。
在给参与者发链接之前，你可以先自己打开一次，把它唤醒。

## 7. 取回数据和分析
`kba-study-data` 仓库 → Code → Download ZIP → 解压，例如解压到 `D:\kba_data`，然后在你电脑的 code 文件夹里运行：
```powershell
python user_study/analyze.py --data "D:\kba_data\kba-study-data-main"
```
昵称在数据仓库的 `nicknames/` 文件夹里，和答题数据分开。

## 以后改了代码怎么办
把改过的文件重新上传到 `kba-study-app` 仓库（覆盖同名文件），Streamlit Cloud 会自动重新部署。数据在另一个仓库里，不受影响。
