"""
Store and restore wireless observation aggregates using SQLite.

SQLite gives the Raspberry Pi durable local storage so aggregate state
can survive collector restarts, reboots, power loss, or temporary loss
of connectivity to AWS.
"""

import sqlite3
from datetime import datetime

from .aggregator import ObservationAggregate


class ObservationDatabase:
    """
    Store ObservationAggregate records in a local SQLite database.
    """

    def __init__(
        self,
        database_path: str,
    ) -> None:
        """
        Open the SQLite database and create its table if needed.
        """

        self.connection = sqlite3.connect(database_path)

        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS observation_aggregates (
                scanner_id TEXT NOT NULL,
                observed_mac TEXT NOT NULL,

                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,

                frame_count INTEGER NOT NULL,
                session_count INTEGER NOT NULL,

                latest_rssi_dbm INTEGER,
                min_rssi_dbm INTEGER,
                max_rssi_dbm INTEGER,
                average_rssi_dbm REAL,

                frequency_mhz INTEGER,
                channel INTEGER,
                band TEXT,

                rssi_total INTEGER NOT NULL,
                rssi_sample_count INTEGER NOT NULL,

                PRIMARY KEY (
                    scanner_id,
                    observed_mac
                )
            )
            """
        )

        self.connection.commit()

    def save(
        self,
        aggregate: ObservationAggregate,
    ) -> None:
        """
        Insert a new aggregate or update the existing record.
        """

        self.connection.execute(
            """
            INSERT INTO observation_aggregates (
                scanner_id,
                observed_mac,
                first_seen,
                last_seen,
                frame_count,
                session_count,
                latest_rssi_dbm,
                min_rssi_dbm,
                max_rssi_dbm,
                average_rssi_dbm,
                frequency_mhz,
                channel,
                band,
                rssi_total,
                rssi_sample_count
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )

            ON CONFLICT (
                scanner_id,
                observed_mac
            )
            DO UPDATE SET
                first_seen = excluded.first_seen,
                last_seen = excluded.last_seen,
                frame_count = excluded.frame_count,
                session_count = excluded.session_count,
                latest_rssi_dbm = excluded.latest_rssi_dbm,
                min_rssi_dbm = excluded.min_rssi_dbm,
                max_rssi_dbm = excluded.max_rssi_dbm,
                average_rssi_dbm = excluded.average_rssi_dbm,
                frequency_mhz = excluded.frequency_mhz,
                channel = excluded.channel,
                band = excluded.band,
                rssi_total = excluded.rssi_total,
                rssi_sample_count = excluded.rssi_sample_count
            """,
            (
                aggregate.scanner_id,
                aggregate.observed_mac,
                aggregate.first_seen.isoformat(),
                aggregate.last_seen.isoformat(),
                aggregate.frame_count,
                aggregate.session_count,
                aggregate.latest_rssi_dbm,
                aggregate.min_rssi_dbm,
                aggregate.max_rssi_dbm,
                aggregate.average_rssi_dbm,
                aggregate.frequency_mhz,
                aggregate.channel,
                aggregate.band,
                aggregate._rssi_total,
                aggregate._rssi_sample_count,
            ),
        )

        self.connection.commit()

    def load_all(
        self,
    ) -> list[ObservationAggregate]:
        """
        Load all saved aggregates from SQLite.
        """

        cursor = self.connection.execute(
            """
            SELECT
                scanner_id,
                observed_mac,
                first_seen,
                last_seen,
                frame_count,
                session_count,
                latest_rssi_dbm,
                min_rssi_dbm,
                max_rssi_dbm,
                average_rssi_dbm,
                frequency_mhz,
                channel,
                band,
                rssi_total,
                rssi_sample_count
            FROM observation_aggregates
            """
        )

        aggregates = []

        for row in cursor:
            aggregate = ObservationAggregate(
                scanner_id=row[0],
                observed_mac=row[1],
                first_seen=datetime.fromisoformat(row[2]),
                last_seen=datetime.fromisoformat(row[3]),
                frame_count=row[4],
                session_count=row[5],
                latest_rssi_dbm=row[6],
                min_rssi_dbm=row[7],
                max_rssi_dbm=row[8],
                average_rssi_dbm=row[9],
                frequency_mhz=row[10],
                channel=row[11],
                band=row[12],
                _rssi_total=row[13],
                _rssi_sample_count=row[14],
            )

            aggregates.append(aggregate)

        return aggregates

    def close(self) -> None:
        """
        Close the SQLite database connection.
        """

        self.connection.close()
