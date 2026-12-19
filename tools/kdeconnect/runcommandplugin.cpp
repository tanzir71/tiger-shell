// SPDX-License-Identifier: GPL-3.0-or-later
// The Tiger build never runs shell strings or imports the user's standalone command list.
#include "runcommandplugin.h"
#include <KPluginFactory>
#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusMessage>
#include <QDBusReply>
#include <QJsonDocument>

K_PLUGIN_CLASS_WITH_JSON(RunCommandPlugin, "kdeconnect_runcommand.json")

static const auto desk = QStringLiteral("io.github.tanzir71.TigerShell");

RunCommandPlugin::RunCommandPlugin(QObject *parent, const QVariantList &args)
    : KdeConnectPlugin(parent, args)
{
}

QString RunCommandPlugin::dbusPath() const
{
    return device()->dbusPath() + QStringLiteral("/runcommand");
}

void RunCommandPlugin::setDeskCommands(const QString &menu)
{
    if (!calledFromDBus() || menu.size() > 2048) {
        return;
    }
    const auto owner = connection().interface()->serviceOwner(desk);
    if (!owner.isValid() || message().service() != owner.value()) {
        return;
    }
    const auto names = QJsonDocument::fromJson(menu.toUtf8()).object();
    QJsonObject next;
    for (auto it = names.constBegin(); it != names.constEnd(); ++it) {
        if (it.value().isString()) {
            next.insert(it.key(), QJsonObject{{QStringLiteral("name"), it.value()},
                                               {QStringLiteral("command"), QStringLiteral("")}});
        }
    }
    if (next != m_commands) {
        m_commands = next;
        sendConfig();
    }
}

void RunCommandPlugin::receivePacket(const NetworkPacket &packet)
{
    if (packet.get<bool>(QStringLiteral("requestCommandList"))) {
        sendConfig();
        return;
    }
    const QString key = packet.get<QString>(QStringLiteral("key"));
    if (!m_commands.contains(key)) {
        return;
    }
    auto request = QDBusMessage::createTargetedSignal(desk, dbusPath(),
        QStringLiteral("org.kde.kdeconnect.device.runcommand"), QStringLiteral("DeskCommand"));
    request << key;
    QDBusConnection::sessionBus().send(request);
}

void RunCommandPlugin::connected()
{
    sendConfig();
}

void RunCommandPlugin::sendConfig()
{
    NetworkPacket packet(QStringLiteral("kdeconnect.runcommand"));
    packet.set(QStringLiteral("canAddCommand"), false);
    packet.set(QStringLiteral("commandList"), QString::fromUtf8(QJsonDocument(m_commands).toJson(QJsonDocument::Compact)));
    sendPacket(packet);
}

#include "moc_runcommandplugin.cpp"
#include "runcommandplugin.moc"
