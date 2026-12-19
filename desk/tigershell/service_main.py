"""Entry point for the user service, with a single event loop on the session bus."""
import asyncio
import logging
import signal
import sys


async def serve() -> int:
    from dbus_fast import BusType, NameFlag, RequestNameReply
    from dbus_fast.aio import MessageBus
    from .cli import BUS, OBJECT
    from .service import Desk

    bus = await MessageBus(bus_type=BusType.SESSION, negotiate_unix_fd=True).connect()
    desk = Desk(bus)
    stopped = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stopped.set)
    try:
        bus.export(OBJECT, desk)
        owner = await bus.request_name(BUS, NameFlag.DO_NOT_QUEUE)
        if owner != RequestNameReply.PRIMARY_OWNER:
            # Fail, so systemd tries again: another program holding the name would receive every desk request.
            logging.error("Another program holds %s. Trying again shortly.", BUS)
            return 1
        await desk.areas.start()
        disconnect = asyncio.create_task(bus.wait_for_disconnect())
        stop = asyncio.create_task(stopped.wait())
        done, pending = await asyncio.wait((disconnect, stop), return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            if task is stop:
                task.cancel()
        for task in done:
            task.result()
    finally:
        await desk.close()
        bus.unexport(OBJECT, desk)
        bus.disconnect()
    return 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        return asyncio.run(serve())
    except (ImportError, OSError, ValueError, NotImplementedError) as error:
        print(f"The desk service is not available here. Check Plasma and python3-dbus-fast: {error}", file=sys.stderr)
        return 4


if __name__ == "__main__":
    sys.exit(main())
