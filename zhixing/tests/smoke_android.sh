#!/usr/bin/env bash
# 知行 App L2 安卓壳冒烟：构建(可选)+安装+启动+Monkey+崩溃检查+截图
# 用法：bash D:/project/zhixing/tests/smoke_android.sh [--build]
set -u
ADB=/d/project/bitdge/android/toolchain/sdk/platform-tools/adb.exe
DIR=/d/project/zhixing/android
PKG=com.zhixing.app
ACT=$PKG/.MainActivity
SHOT=/d/project/data/tmp/zx_smoke_$(date +%H%M%S).png

if [ "${1:-}" = "--build" ]; then
  D:/project/.venv/Scripts/python.exe "$DIR/build.py" || exit 1
fi
APK=$(ls -t "$DIR"/app/build/zhixing-*.apk | head -1)

echo "== install $APK =="
"$ADB" install -r "$APK" | tail -1
echo "== launch =="
"$ADB" shell am start -n $ACT >/dev/null; sleep 4
"$ADB" shell "ps -A | grep $PKG" || { echo "FAILED: 进程未起"; exit 1; }
"$ADB" exec-out screencap -p > "$SHOT" && echo "启动截图: $SHOT"

echo "== monkey 500 =="
"$ADB" logcat -c
"$ADB" shell monkey -p $PKG --throttle 250 -v 500 2>&1 | grep -E "Events injected|Monkey finished"
CRASH=$("$ADB" logcat -d 2>/dev/null | grep -c "FATAL EXCEPTION")
CONSOLE_ERR=$("$ADB" logcat -d 2>/dev/null | grep -ci "chromium.*CONSOLE.*[Ee]rror")
"$ADB" shell "ps -A | grep $PKG" >/dev/null && ALIVE=1 || ALIVE=0

echo "== 结果 =="
echo "崩溃数: $CRASH | JS控制台错误: $CONSOLE_ERR | 进程存活: $ALIVE"
[ "$CRASH" = "0" ] && [ "$ALIVE" = "1" ] && echo "SMOKE PASS" || { echo "SMOKE FAIL"; exit 1; }
