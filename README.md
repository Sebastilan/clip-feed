# Clip Feed · 本地短视频流

按专题上下划视频，点一下暂停，再点画面中的位置就能复制带时间、坐标的问句。长按专题可排序，归档不删除文件。

1. 准备 Python 3.10+。在仓库根目录新建 v 文件夹，将两段自有 MP4 放为 v/one.mp4 和 v/two.mp4。仓库不附视频。
2. 按 feed.json 示例修改标题、专题、集号、总集数和时长（秒）。id 保持唯一，文件名仅用英文、数字、下划线和短横线，扩展名 .mp4。
3. 运行 python3 server.py，浏览器打开 http://localhost:8000/ 。退出按 Ctrl+C。离线自检：python3 test_local.py。

仅限本机单人使用，无登录。不要开放到公网或导入不可信清单。归档与进度写入 state，提问记录保存在浏览器本地，复制不等于发送。没有自动问答、视频生成或发布功能。pub 仅是标签。

可选安卓壳：Linux 环境安装 JDK 17、Android SDK Platform 34、Build Tools 34.0.0 和 zip，设置 ANDROID_HOME 后运行 bash android/build.sh。自行签名 android/player-unsigned.apk 再安装。用 USB 调试连接自己的设备，运行 adb reverse tcp:8000 tcp:8000 后打开应用。断开转发后应用无法访问电脑服务。
