# immortalwrt-build

三台路由器的 ImmortalWrt 固件，每周六凌晨自动编译，成品在 [Releases](../../releases)，每台只留最近 4 版。

| 设备 | 配置 | 源码 | 升级用的文件 |
|---|---|---|---|
| x86 | `x86.config` | [immortalwrt/immortalwrt](https://github.com/immortalwrt/immortalwrt) `openwrt-25.12` | `*-combined-efi.img.gz` |
| Redmi AX6000（stock 分区） | `ax6000.config` | [padavanonly/immortalwrt-mt798x-24.10](https://github.com/padavanonly/immortalwrt-mt798x-24.10) `openwrt-24.10-6.6` | `*-squashfs-sysupgrade.bin` |
| Newifi 3（D2） | `newifi3.config` | [immortalwrt/immortalwrt](https://github.com/immortalwrt/immortalwrt) `openwrt-25.12` | `*-squashfs-sysupgrade.bin` |

- **手动编译**：Actions → 编译固件 → Run workflow。
- **改包**：三台做法相同：临时克隆上表对应的源码，按 `.github/workflows/build.yml` 加好 feed 和包，把对应的配置文件复制为 `.config`，`make menuconfig` 改完再覆盖回去，提交并推送。新包如果不在现有 feed 里，还要在 `.github/workflows/build.yml` 里加源。
- **定时停了**：公开仓库连续 60 天没有活动，GitHub 会停掉定时任务，到 Actions 页面点 Enable workflow 恢复。
