# -*- coding: utf-8 -*-
"""
知行（KnowAct）安卓 APK 构建脚本（无 Gradle，复用 bitdge toolchain）：
  aapt2 compile/link（含 -A 打包网页资产）-> javac -> d8 -> zipalign -> apksigner

用法：
  python build.py            # 构建 app/build/zhixing-v0.1.0.apk（自动建 debug keystore）
  python build.py install    # 构建 + adb install 到连接的设备/模拟器
  python build.py clean
"""

import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "app")
BITDGE_TC = os.path.abspath(os.path.join(HERE, "..", "..", "bitdge", "android", "toolchain"))
TC = os.environ.get("ZHIXING_TC") or BITDGE_TC
OUT = os.path.join(APP, "build")

VERSION = "0.3.0"

JDK = os.environ.get("ZHIXING_JDK") or os.path.join(TC, "jdk17", "jdk-17.0.21.1+2")
SDK = os.environ.get("ZHIXING_SDK") or os.path.join(TC, "sdk")
BUILD_TOOLS = os.path.join(SDK, "build-tools", "34.0.0")
ANDROID_JAR = os.path.join(SDK, "platforms", "android-34", "android.jar")
KEYSTORE = os.path.join(HERE, "zhixing.keystore")

IS_WIN = os.name == "nt"


def tool(name):
    exe = os.path.join(BUILD_TOOLS, name + (".exe" if IS_WIN else ""))
    if os.path.exists(exe):
        return exe
    return os.path.join(BUILD_TOOLS, name + (".bat" if IS_WIN else ""))


def run(cmd, **kw):
    print("+", " ".join(cmd) if isinstance(cmd, list) else cmd)
    env = dict(os.environ)
    env["PATH"] = os.path.join(JDK, "bin") + os.pathsep + env.get("PATH", "")
    if IS_WIN and cmd[0].endswith(".bat"):
        cmd = ["cmd", "/c"] + list(cmd)
    r = subprocess.run(cmd, env=env, **kw)
    if r.returncode != 0:
        raise SystemExit(f"FAILED ({r.returncode}): {cmd}")


def collect_java(root):
    out = []
    for dp, _, fns in os.walk(root):
        for fn in fns:
            if fn.endswith(".java"):
                out.append(os.path.join(dp, fn))
    return sorted(out)


def build():
    if not os.path.isdir(SDK) or not os.path.exists(ANDROID_JAR):
        raise SystemExit(f"Android SDK 未就绪：{SDK}")

    assets = os.path.join(APP, "assets")
    gen = os.path.join(APP, "gen")
    obj = os.path.join(APP, "obj")
    dex = os.path.join(APP, "dex")
    for d in (gen, obj, dex):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)

    res = os.path.join(APP, "res")
    manifest = os.path.join(APP, "AndroidManifest.xml")
    compiled = os.path.join(obj, "res.zip")
    unsigned = os.path.join(obj, "unsigned.apk")
    aligned = os.path.join(obj, "aligned.apk")
    final = os.path.join(OUT, f"zhixing-v{VERSION}.apk")

    run([tool("aapt2"), "compile", "--dir", res, "-o", compiled])
    run([tool("aapt2"), "link",
         "-o", unsigned,
         "-I", ANDROID_JAR,
         "--manifest", manifest,
         "--java", gen,
         "-A", assets,
         "--min-sdk-version", "29",
         "--target-sdk-version", "34",
         "--version-code", "1",
         "--version-name", VERSION,
         compiled])

    srcs = collect_java(os.path.join(APP, "src")) + collect_java(gen)
    run([os.path.join(JDK, "bin", "javac" + (".exe" if IS_WIN else "")),
         "-encoding", "utf-8", "-source", "11", "-target", "11",
         "-classpath", ANDROID_JAR, "-d", obj] + srcs)

    classes = []
    for dp, _, fns in os.walk(obj):
        for fn in fns:
            if fn.endswith(".class"):
                classes.append(os.path.join(dp, fn))
    run([tool("d8"), "--min-api", "29", "--lib", ANDROID_JAR, "--output", dex] + classes)

    with_apk = os.path.join(obj, "with-dex.apk")
    with zipfile.ZipFile(unsigned) as zin, \
         zipfile.ZipFile(with_apk, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            zi.external_attr = item.external_attr
            zi.compress_type = zipfile.ZIP_STORED if item.filename.endswith(".dex") else zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
        zout.write(os.path.join(dex, "classes.dex"), "classes.dex",
                   compress_type=zipfile.ZIP_STORED)

    run([tool("zipalign"), "-f", "-p", "4", with_apk, aligned])

    if not os.path.exists(KEYSTORE):
        run([os.path.join(JDK, "bin", "keytool" + (".exe" if IS_WIN else "")),
             "-genkeypair", "-v", "-keystore", KEYSTORE,
             "-alias", "zhixing", "-keyalg", "RSA", "-keysize", "2048",
             "-validity", "10000",
             "-storepass", "zhixing123", "-keypass", "zhixing123",
             "-dname", "CN=Zhixing, OU=Dev, O=KnowAct"])
    if os.path.exists(final):
        os.remove(final)
    run([tool("apksigner"), "sign",
         "--ks", KEYSTORE, "--ks-pass", "pass:zhixing123",
         "--out", final, aligned])

    size = os.path.getsize(final)
    print(f"\nOK -> {final} ({size/1024:.0f} KB)")


def install():
    build()
    apk = os.path.join(OUT, f"zhixing-v{VERSION}.apk")
    adb = os.path.join(SDK, "platform-tools", "adb" + (".exe" if IS_WIN else ""))
    run([adb, "install", "-r", apk])


if __name__ == "__main__":
    if "clean" in sys.argv:
        shutil.rmtree(os.path.join(APP, "build"), ignore_errors=True)
        for d in ("gen", "obj", "dex"):
            shutil.rmtree(os.path.join(APP, d), ignore_errors=True)
        print("cleaned")
    elif "install" in sys.argv:
        install()
    else:
        build()
