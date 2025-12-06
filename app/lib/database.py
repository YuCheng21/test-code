import sys
from pathlib import Path
import asyncio
import asyncpg
import threading
import time
from datetime import datetime
from typing import Optional, Any, List
import random

# sys.path.append(str(Path(__file__).parent.parent.parent))
from app.lib.logger import Logger
from app.lib.settings import Settings


settings = Settings()

logger = Logger()
category = 'app/database'
current_logger = logger(category)
logger.create_logger(category=category)


class PostgreSQL():
    """A class representing a PostgreSQL database connection."""
    LIFEBIT_INTERVAL = 5
    RECONNECT_INTERVAL = 5

    def __init__(self) -> None:
        self._connection: Optional[asyncpg.Connection] = None

        self._host = settings.postgresql.host
        self._port = settings.postgresql.port
        self._user = settings.postgresql.user
        self._password = settings.postgresql.password
        self._database = settings.postgresql.database
        self._timeout = settings.postgresql.timeout

        self._database_thread = threading.Thread()
        self._event_loop = None
        self._is_running = False

        self._is_alive = False

        self._listeners = []

        self._is_offline_test = False

    @property
    def is_offline_test(self) -> bool:
        return self._is_offline_test

    @is_offline_test.setter
    def is_offline_test(self, value: bool) -> None:
        self._is_offline_test = value

    @property
    def is_alive(self) -> bool:
        return self._is_alive

    @property
    def is_running(self) -> bool:
        return self._is_running

    def add_listener(self, notification_name, callback):
        self._listeners.append((notification_name, callback))

    @property
    def host(self) -> str:
        return self._host

    @host.setter
    def host(self, value: str) -> None:
        self._host = value

    @property
    def port(self) -> int:
        return self._port

    @port.setter
    def port(self, value: int) -> None:
        self._port = value

    @property
    def user(self) -> str:
        return self._user

    @user.setter
    def user(self, value: str) -> None:
        self._user = value

    @property
    def password(self) -> str:
        return self._password

    @password.setter
    def password(self, value: str) -> None:
        self._password = value

    @property
    def database(self) -> str:
        return self._database

    @database.setter
    def database(self, value: str) -> None:
        self._database = value

    @property
    def timeout(self) -> int:
        return self._timeout

    @timeout.setter
    def timeout(self, value: int) -> None:
        self._timeout = value

    async def connect(self) -> bool:
        try:
            self._connection = await asyncpg.connect(
                host=self._host, port=self._port, user=self._user, password=self._password,
                database=self._database, timeout=self._timeout
            )
            return True
        except Exception as e:
            current_logger.error(f"Database - Connect: {e}")
            return False

    async def close(self, timeout: Optional[int] = None) -> bool:
        try:
            if self._connection:
                await self._connection.close(timeout=timeout)
                self._connection = None
            return True
        except Exception as e:
            current_logger.error(f"Database - Close: {e}")
            return False

    def terminate(self) -> bool:
        try:
            if self._connection:
                self._connection.terminate()
                self._connection = None
            return True
        except Exception as e:
            current_logger.error(f"Database - Terminate: {e}")
            return False

    async def get_table_columns(self, table_name: str) -> Optional[List[str]]:
        try:
            query = f"""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = '{table_name}'
            ORDER BY ordinal_position
            """
            rows = await self._connection.fetch(query)
            columns = [row['column_name'] for row in rows]
            return columns
        except Exception as e:
            current_logger.error(f"Database - GetTableColumns: {e}")
            return None

    async def _add_listener(self, notification_name: str, callback: Any, table_name: str = None) -> bool:
        if table_name is None:
            table_name = notification_name
        try:
            if self._connection:
                columns = await self.get_table_columns(table_name)
                if columns:
                    await self._connection.add_listener(notification_name, lambda *args: callback(columns, *args))
            return True
        except Exception as e:
            current_logger.error(f"Database - Listener: {e}")
            return False

    async def get_database_time(self, timeout: Optional[int] = None) -> Optional[datetime]:
        try:
            command: str = "SELECT now()"
            sys_time: asyncpg.Record = await self._connection.fetchrow(command, timeout=timeout)
            epoch: float = time.mktime(sys_time[0].timetuple())  # Convert time zone
            offset: datetime = datetime.fromtimestamp(epoch) - datetime.utcfromtimestamp(epoch)
            database_time: datetime = sys_time[0] + offset
            return database_time
        except Exception as e:
            current_logger.error(f"Database - GetDatabaseTime: {e}")
            return None

    async def _reconnect(self):
        """重新連接並重新設置監聽器。"""
        while self._is_running:
            try:
                current_logger.info("Attempting to reconnect...")
                if await self.connect():
                    current_logger.info("Database - Reconnected successfully.")
                    # 重新設置監聽器
                    for notification_name, callback in self._listeners:
                        await self._add_listener(notification_name, callback)
                    break
            except Exception as e:
                current_logger.error(f"Database - Reconnect failed: {e}")
            current_logger.info("Retrying in 5 seconds...")
            await asyncio.sleep(self.RECONNECT_INTERVAL)

    async def _connect(self):
        """持續監控連接狀態，如果斷開則自動重連。"""
        while self._is_running:
            try:
                await self._connection.execute("SELECT 1")
                self._is_alive = True
            except (asyncpg.ConnectionDoesNotExistError,
                    asyncpg.PostgresConnectionError,
                    asyncpg.exceptions.InterfaceError):
                self._is_alive = False
                # current_logger.error("Database - Connection lost. Attempting to reconnect...")
                await self._reconnect()
            await asyncio.sleep(self.LIFEBIT_INTERVAL)

    async def _create(self):
        if await self.connect():
            for notification_name, callback in self._listeners:
                await self._add_listener(notification_name, callback)
            await self._connect()
        await self.close()

    def _offline_test(self):
        offline_test = OfflineTest(self._listeners)
        while self._is_running:
            offline_test.single_loop()

    def _online_run(self):
        self._event_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._event_loop)
        self._event_loop.run_until_complete(self._create())

    def _run(self):
        if self._is_offline_test:
            self._offline_test()
        else:
            self._online_run()

    def start(self):
        if self._is_running is False and self._database_thread.is_alive() is True:
            self._database_thread.join()
        self._is_running = True
        if self._database_thread.is_alive() is False:
            self._database_thread = threading.Thread(target=self._run)
            self._database_thread.daemon = True
            self._database_thread.start()

    def stop(self):
        if self._is_running is True:
            self._is_running = False

    # def start(self):
    #     self._is_running = True
    #     if not self.thread.is_alive():
    #         self.thread = threading.Thread(target=self._loop)
    #         self.thread.daemon = True
    #         self.thread.start()

    # def stop(self):
    #     self._is_running = False
    #     if self.thread.is_alive():
    #         self.thread.join()


class OfflineTest:
    def __init__(self, listeners) -> None:
        self._listeners = listeners
        self.conn = None
        self.pid = None
        self.channel = None
        self.shuttles = [{'name': f'{rgv.shuttle_id}', 'lifebit': '0', 'stations': []} for rgv in settings.rgv]
        self.stations = [
            'AS002', 'AT501C003', 'AX001', 'AC503', 'AW001', 'AW501C004', 'AS001','AW002',
            'AC504', 'AW502', 'AC001', 'AS003', 'AC501', 'AC002', 'AT001', 'AC502'
        ]
        self.shuttle_status_columns = [
            'UpdateTime', 'Name', 'LifeBit_PI', 'Station_Target', 'Station_Current',
            'Station_Last', 'Status', 'Warning', 'Alarm', 'HaveFlag'
        ]

        self.station_status_columns = [
            'UpdateTime', 'Name', 'Action', 'Shuttle_Name', 'IsLock', 'Speed_Default',
          'Status', 'Warning', 'Alarm', 'LoadUnloadTime', 'Shuttle_Entry_Name', 'Shuttle_Leave_Name', 'RemoveShuttle']


    def shuttle_status_payload(self, update_time: str, name: str, lifebit: str, current_station: str) -> str:
        return f'UPDATE,{update_time},{name},{lifebit},AS000,{current_station},AS000,Moving,Null,Null,False'

    def station_status_payload(self, update_time: str, station_name, shuttle_name):
        return f'UPDATE,{update_time},{station_name},NULL,{shuttle_name},True,Low,,,,,;,;,false'

    def single_loop(self):
        for shuttle in self.shuttles:
            name = shuttle['name']
            if len(shuttle['stations']) <= 0:
                shuttle['stations'] = self.stations.copy()
                shuttle['stations'].reverse()
            current_station = shuttle['stations'].pop()
            shuttle['lifebit'] = '1' if shuttle['lifebit'] == '0' else '0'
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
            shuttle_status_payload = self.shuttle_status_payload(now, name, shuttle['lifebit'], current_station)
            station_status_payload = self.station_status_payload(now, current_station, name)
            for notification_name, callback in self._listeners:
                if notification_name == 'Shuttle_Status_PI':
                    callback(self.shuttle_status_columns, self.conn, self.pid, self.channel, shuttle_status_payload)
                elif notification_name == 'Station_Status':
                    callback(self.station_status_columns, self.conn, self.pid, self.channel, station_status_payload)
            time.sleep(random.uniform(0, 3))


if __name__ == "__main__":
    logger.set_level(Logger.DEBUG)

    database = PostgreSQL()

    def display(columns, conn, pid, channel, payload):
        values = payload.split(',')[1:]
        data = dict(zip(columns, values))
        current_logger.info(f"Data: {data['UpdateTime']}")

    database.add_listener("Shuttle_Status_PI", display)

    try:
        while True:
            command = input("Enter command: ").strip().lower()
            if command == "start":
                database.start()
            elif command == "stop":
                database.stop()
            elif command == "alive":
                current_logger.info(f"Database is alive: {database.is_alive}")
    except KeyboardInterrupt:
        database.close()
        current_logger.info("Program terminated")
