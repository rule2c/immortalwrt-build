# immortalwrt-build

四台路由器的 ImmortalWrt 固件，每周六凌晨自动编译，成品在 [Releases](../../releases)，每台只留最近 2 版。

| 设备 | 配置 | 源码 | 升级用的文件 |
|---|---|---|---|
| x86 | `x86.config` | [immortalwrt/immortalwrt](https://github.com/immortalwrt/immortalwrt) `openwrt-25.12` | `*-combined-efi.img.gz` |
| Redmi AX6000（stock 分区） | `ax6000.config` | [padavanonly/immortalwrt-mt798x-24.10](https://github.com/padavanonly/immortalwrt-mt798x-24.10) `openwrt-24.10-6.6` | `*-squashfs-sysupgrade.bin` |
| Newifi 3（D2） | `newifi3.config` | [immortalwrt/immortalwrt](https://github.com/immortalwrt/immortalwrt) `openwrt-25.12` | `*-squashfs-sysupgrade.bin` |
| Netgear WNDR4300 v1 | `wndr4300.config` | [immortalwrt/immortalwrt](https://github.com/immortalwrt/immortalwrt) `openwrt-25.12` | `*-squashfs-sysupgrade.bin`，原厂固件首刷用 `*-squashfs-factory.img` |

WNDR4300 的固件只当有线 AP 用：没有 DHCP、防火墙和拨号，默认 IP 192.168.1.61，网线插 LAN 口。v2 硬件不同，不能刷。

- **手动编译**：Actions → 编译固件 → Run workflow。
- **改包**：做法相同：临时克隆上表对应的源码，按 `.github/workflows/build.yml` 加好 feed 和包，把对应的配置文件复制为 `.config`，`make menuconfig` 改完再覆盖回去，提交并推送。`wndr4300.config` 只写了和默认不同的项，改完用 `./scripts/diffconfig.sh` 导出再覆盖。新包如果不在现有 feed 里，还要在 `.github/workflows/build.yml` 里加源。
- **定时停了**：公开仓库连续 60 天没有活动，GitHub 会停掉定时任务，到 Actions 页面点 Enable workflow 恢复。
