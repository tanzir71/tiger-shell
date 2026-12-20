import QtQuick
import org.kde.plasma.private.battery as Battery

Battery.BatteryControlModel {
    readonly property bool available: hasInternalBatteries
    readonly property bool charging: state === Battery.BatteryControlModel.Charging
    readonly property real remaining: smoothedRemainingMsec > 0 ? smoothedRemainingMsec : remainingMsec
}
