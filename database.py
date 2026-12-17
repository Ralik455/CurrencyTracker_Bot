import aiosqlite


DB_NAME = "currency.db"


async def init_db():

    async with aiosqlite.connect(DB_NAME) as db:

        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                currency TEXT,
                target REAL,
                triggered INTEGER DEFAULT 0
            )
        """)

        await db.commit()


async def add_user(user_id):

    async with aiosqlite.connect(DB_NAME) as db:

        await db.execute(
            "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
            (user_id,)
        )

        await db.commit()


async def add_alert(user_id, currency, target):

    async with aiosqlite.connect(DB_NAME) as db:

        await db.execute("""
            INSERT INTO alerts (user_id, currency, target)
            VALUES (?, ?, ?)
        """, (user_id, currency, target))

        await db.commit()


async def get_alerts():

    async with aiosqlite.connect(DB_NAME) as db:

        cursor = await db.execute("""
            SELECT id, user_id, currency, target
            FROM alerts
            WHERE triggered = 0
        """)

        return await cursor.fetchall()


async def mark_alert_triggered(alert_id):

    async with aiosqlite.connect(DB_NAME) as db:

        await db.execute("""
            UPDATE alerts
            SET triggered = 1
            WHERE id = ?
        """, (alert_id,))

        await db.commit()


async def get_user_alerts(user_id):

    async with aiosqlite.connect(DB_NAME) as db:

        cursor = await db.execute("""
            SELECT id, currency, target
            FROM alerts
            WHERE user_id = ?
            ORDER BY id DESC
        """, (user_id,))

        return await cursor.fetchall()


async def delete_alert(alert_id, user_id):

    async with aiosqlite.connect(DB_NAME) as db:

        cursor = await db.execute("""
            DELETE FROM alerts
            WHERE id = ? AND user_id = ?
        """, (alert_id, user_id))

        await db.commit()

        return cursor.rowcount > 0