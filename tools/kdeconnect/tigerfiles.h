// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <QBuffer>
#include <QDBusMessage>
#include <QRegularExpression>
#include <QStorageInfo>
#include <QTimer>

namespace TigerFiles
{
inline bool valid(const QString &name)
{
    static const QRegularExpression pattern(QStringLiteral("^tiger-(receipt|arrived|want|folder|view)-[0-9]{1,16}\\.json\\z"));
    return pattern.match(name).hasMatch();
}

inline QDBusMessage signal(SharePlugin *plugin, const QString &member)
{
    return QDBusMessage::createTargetedSignal(QStringLiteral("io.github.tanzir71.TigerShell"),
        plugin->dbusPath(), QStringLiteral("org.kde.kdeconnect.device.share"), member);
}

inline void arrived(SharePlugin *plugin, const QString &path)
{
    auto message = signal(plugin, QStringLiteral("FileArrived"));
    message << path;
    QDBusConnection::sessionBus().send(message);
}

inline bool outOfSpace(SharePlugin *plugin, const QUrl &destination, const NetworkPacket &packet)
{
    if (!destination.isLocalFile() || packet.payloadSize() <= 0) {
        return false;
    }
    const QFileInfo target(destination.toLocalFile());
    const QStorageInfo volume(target.absolutePath());
    if (!volume.isValid() || !volume.isReady() || volume.bytesAvailable() < 0
        || volume.bytesAvailable() >= packet.payloadSize()) {
        return false;
    }
    auto message = signal(plugin, QStringLiteral("NotEnoughSpace"));
    message << target.fileName() << qint64(packet.payloadSize());
    QDBusConnection::sessionBus().send(message);
    if (const auto stream = packet.payload()) {
        stream->close();
    }
    return true;
}

inline void receive(SharePlugin *plugin, const QString &name, const NetworkPacket &packet)
{
    const auto stream = packet.payload();
    const auto size = packet.payloadSize();
    if (!stream) {
        return;
    }
    if (!valid(name) || size < 1 || size > 65536
        || plugin->findChildren<QTimer *>(QStringLiteral("tiger-transfer")).size() >= 16) {
        stream->close();
        return;
    }
    auto *deadline = new QTimer(plugin);
    deadline->setObjectName(QStringLiteral("tiger-transfer"));
    deadline->setSingleShot(true);
    QObject::connect(deadline, &QTimer::timeout, deadline, [deadline, stream] {
        stream->close();
        deadline->deleteLater();
    });
    deadline->start(30000);
    auto bytes = QSharedPointer<QByteArray>::create();
    auto read = [deadline, plugin, stream, bytes, name, size] {
        if (!deadline->isActive() || !stream->bytesAvailable()) {
            return;
        }
        *bytes += stream->read(size - bytes->size() + 1);
        if (bytes->size() < size) {
            return;
        }
        deadline->stop();
        if (bytes->size() == size) {
            auto message = signal(plugin, QStringLiteral("TigerMessage"));
            message << name << *bytes;
            QDBusConnection::sessionBus().send(message);
        }
        stream->close();
        deadline->deleteLater();
    };
    QObject::connect(stream.data(), &QIODevice::readyRead, deadline, read);
    read();
}
}

bool SharePlugin::sendTigerMessage(const QString &filename, const QByteArray &data)
{
    if (!TigerFiles::valid(filename) || data.isEmpty() || data.size() > 65536) {
        return false;
    }
    NetworkPacket packet(PACKET_TYPE_SHARE_REQUEST);
    packet.set(QStringLiteral("filename"), filename);
    packet.set(QStringLiteral("numberOfFiles"), 1);
    packet.set(QStringLiteral("totalPayloadSize"), data.size());
    auto input = QSharedPointer<QBuffer>::create();
    input->setData(data);
    packet.setPayload(input, data.size());
    return sendPacket(packet);
}
