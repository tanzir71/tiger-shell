// SPDX-License-Identifier: GPL-3.0-only
#include <core/kdeconnectplugin.h>
#include <KPluginFactory>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QRegularExpression>
#include <QTimer>

class TigerVoice final : public KdeConnectPlugin
{
    Q_OBJECT
public:
    using KdeConnectPlugin::KdeConnectPlugin;

    void receivePacket(const NetworkPacket &packet) override
    {
        static const QRegularExpression pattern(QStringLiteral("^tiger-voice-[0-9]{1,16}\\.ogg\\z"));
        auto input = packet.payload();
        if (!input) {
            return;
        }
        if (stream || packet.payloadSize() < 1 || packet.payloadSize() > 16 * 1024 * 1024
            || !pattern.match(packet.get<QString>(QStringLiteral("filename"))).hasMatch()) {
            input->close();
            return;
        }
        stream = input;
        size = packet.payloadSize();
        deadline.setSingleShot(true);
        connect(&deadline, &QTimer::timeout, this, &TigerVoice::clear, Qt::UniqueConnection);
        deadline.start(90000);
        connect(input.data(), &QIODevice::readyRead, this, &TigerVoice::receive);
        receive();
    }

private:
    void receive()
    {
        if (!stream || !stream->bytesAvailable()) {
            return;
        }
        bytes += stream->read(size - bytes.size() + 1);
        if (bytes.size() < size) {
            return;
        }
        if (bytes.size() == size && bytes.startsWith("OggS")) {
            auto message = QDBusMessage::createTargetedSignal(QStringLiteral("io.github.tanzir71.TigerShell"),
                device()->dbusPath(), QStringLiteral("org.kde.kdeconnect.device.tigervoice"), QStringLiteral("Recording"));
            message << bytes;
            QDBusConnection::sessionBus().send(message);
        }
        clear();
    }

    void clear()
    {
        deadline.stop();
        if (stream) {
            disconnect(stream.data(), nullptr, this, nullptr);
            stream->close();
            stream.reset();
        }
        bytes.clear();
    }

    QTimer deadline;
    QSharedPointer<QIODevice> stream;
    QByteArray bytes;
    qint64 size = 0;
};

K_PLUGIN_CLASS_WITH_JSON(TigerVoice, "kdeconnect_tigervoice.json")
#include "tigervoice.moc"
