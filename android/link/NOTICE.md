# Third-Party Notices (`:link`)

The `:link` module adapts networking, TLS, identity, pairing, Wi-Fi (LAN/mDNS), and Bluetooth link code from KDE Connect Android:

- Upstream repository: `https://github.com/KDE/kdeconnect-android`
- Upstream commit: `14c24c5` (19 December 2026)
- Upstream licence: `GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL`
- Used in Tiger Shell under: `GPL-3.0-or-later`

## Adapted files

| Tiger Shell file | Upstream path (`src/main/java/org/kde/kdeconnect/`) | Summary of changes |
|---|---|---|
| `kde/NetworkPacket.kt` | `NetworkPacket.kt` | Repackaged for Tiger Shell `:link` |
| `kde/DeviceInfo.kt` | `DeviceInfo.kt` | Removed KDE drawable helpers; uses Tiger Shell `TrustedDevices` |
| `kde/PairingHandler.kt` | `PairingHandler.kt` | Decoupled from `Device.kt` and Android string resources via typed `PairingError` |
| `kde/helpers/JsonHelper.kt` | `helpers/JsonHelper.kt` | Repackaged for Tiger Shell `:link` |
| `kde/helpers/RandomHelper.kt` | `helpers/RandomHelper.kt` | Repackaged for Tiger Shell `:link` |
| `kde/helpers/ThreadHelper.kt` | `helpers/ThreadHelper.kt` | Repackaged and removed `BuildConfig` dependency |
| `kde/helpers/Closeable.kt` | `extensions/Closeable.kt` | Repackaged for Tiger Shell `:link` |
| `kde/helpers/BoundedLineReader.kt` | `helpers/BoundedLineReader.kt` | Repackaged for Tiger Shell `:link` |
| `kde/helpers/NetworkHelper.kt` | `helpers/NetworkHelper.kt` | Repackaged for Tiger Shell `:link` |
| `kde/helpers/DeviceHelper.kt` | `helpers/DeviceHelper.kt` | Removed internet device-name lookup and KDE plugin registry; declares Tiger Shell capabilities only |
| `kde/helpers/TrustedDevices.kt` | `helpers/TrustedDevices.kt` | Repackaged for Tiger Shell `:link` |
| `kde/helpers/security/ConstantTimeCompare.kt` | `helpers/security/ConstantTimeCompare.kt` | Repackaged for Tiger Shell `:link` |
| `kde/helpers/security/RsaHelper.kt` | `helpers/security/RsaHelper.kt` | Uses private app `SharedPreferences` instead of `androidx.preference` |
| `kde/helpers/security/SslHelper.kt` | `helpers/security/SslHelper.kt` | Uses private app `SharedPreferences` instead of `androidx.preference` |
| `kde/backends/BaseLink.kt` | `backends/BaseLink.kt` | Replaced `Device.SendPacketStatusCallback` with `SendPacketCallback` |
| `kde/backends/BaseLinkProvider.kt` | `backends/BaseLinkProvider.kt` | Repackaged for Tiger Shell `:link` |
| `kde/backends/lan/LanLink.kt` | `backends/lan/LanLink.kt` | Replaced `Device.SendPacketStatusCallback` with `SendPacketCallback` |
| `kde/backends/lan/LanLinkProvider.kt` | `backends/lan/LanLinkProvider.kt` | Removed KDE `TrustedNetworkHelper` and `CustomDevicesActivity` UI coupling; added direct address list API |
| `kde/backends/lan/MdnsDiscovery.kt` | `backends/lan/MdnsDiscovery.kt` | Removed KDE `TrustedNetworkHelper` coupling |
| `kde/backends/lan/NsdResolveQueue.kt` | `backends/lan/NsdResolveQueue.kt` | Repackaged for Tiger Shell `:link` |
| `kde/backends/bluetooth/ConnectionMultiplexer.kt` | `backends/bluetooth/ConnectionMultiplexer.kt` | Repackaged for Tiger Shell `:link` |
| `kde/backends/bluetooth/BluetoothLink.kt` | `backends/bluetooth/BluetoothLink.kt` | Replaced `Device.SendPacketStatusCallback` with `SendPacketCallback`; synchronized writes |
| `kde/backends/bluetooth/BluetoothLinkProvider.kt` | `backends/bluetooth/BluetoothLinkProvider.kt` | Enabled by default; uses `BluetoothManager`, Android 12+ permission checks, and tracks desks without the Bluetooth service |
