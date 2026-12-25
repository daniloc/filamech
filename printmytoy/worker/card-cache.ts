// Shared by all regions through the named cards Durable Object. Only the
// rendered image and a digest of the validated recipe need to persist.
export const cardLifetime = 86400
export class CardCache {
  private sql: SqlStorage
  constructor(sql: SqlStorage) {
    this.sql = sql
    sql.exec(
      'CREATE TABLE IF NOT EXISTS previews (id BLOB PRIMARY KEY, expires INTEGER NOT NULL, jpeg BLOB NOT NULL)'
    )
  }
  get(id: ArrayBuffer, now = Date.now()) {
    return this.sql
      .exec<{ jpeg: ArrayBuffer; expires: number }>(
        'SELECT jpeg, expires FROM previews WHERE id=? AND expires>?',
        id,
        now
      )
      .toArray()[0]
  }
  put(id: ArrayBuffer, jpeg: ArrayBuffer, now = Date.now()) {
    const expires = now + cardLifetime * 1000
    this.sql.exec('INSERT OR REPLACE INTO previews VALUES (?, ?, ?)', id, expires, jpeg)
    this.sql.exec(
      'DELETE FROM previews WHERE rowid IN (SELECT rowid FROM previews ORDER BY expires DESC, rowid DESC LIMIT -1 OFFSET 128)'
    )
    return expires
  }
  prune(now = Date.now()) {
    this.sql.exec('DELETE FROM previews WHERE expires<=?', now)
    return this.sql
      .exec<{ expires: number }>('SELECT expires FROM previews ORDER BY expires LIMIT 1')
      .toArray()[0]?.expires
  }
}
