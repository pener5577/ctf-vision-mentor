# CTF AES 与国密 SM4 原生窗口练习

两项练习使用相同的 [ASCII 明文和密钥](../../web/practice/files/mentor-block-ciphers.json)。从项目根目录运行其中一条命令，终端会逐步显示操作、观察重点和当时的窗口截图。每完成一步，回到终端按 Enter 继续。

| 命令 | 实测界面 | 加密后的显示值 |
| --- | --- | --- |
| `py -3 examples/ctfos-crypto-practice/replay.py aes` | CTF_AES 加解密工具，2021.11.16，ECB、HEX | `DCA918DDD31FB3D86A25848F0EC23747` |
| `py -3 examples/ctfos-crypto-practice/replay.py sm4` | CTF_国密SM4 加解密工具，2021.07.20，ECB | `j7Tgr9lWLS24NE9GWqn7mQ==` |

明文 `MENTOR-OK` 占 9 字节，密钥 `MENTOR-KEY-12345` 占 16 字节。两款工具的 ECB 模式都保留空的 IV 栏。加密后，AES 窗口的「输出to输入」和 SM4 窗口的「输出复制输入」会把密文移入上方并清空下方。点击「解密」，下方应重新显示 `MENTOR-OK`。

本次还用独立密码库核对了填充字节。用同一密钥解开 AES 窗口的一个密文块，得到 9 个原文字节和 7 个 `00`。对 SM4 窗口的 Base64 结果解码并解开密文块，得到相同原文和 7 个 `07`，符合 PKCS#7 填充。窗口里可直接核对的是密文和恢复后的文本。

默认工具目录为 `D:\CTF-OS-Tools\From-CTF-OS`。如果安装目录不同，可传入 `--root`，或设置 `CTF_OS_NATIVE_ROOT` 指向含 `CTF-AES` 和 `SM4` 子目录的路径。
