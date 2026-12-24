// A replaceable geometry cache. The model recipes are saved independently so
// browser eviction or a CAD revision can always fall back to a fresh build.
let db: Promise<IDBDatabase> | undefined
function database() {
  return (db ??= new Promise<IDBDatabase>((resolve, reject) => {
    const request = indexedDB.open('printmytoy-checked', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('models')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
    request.onblocked = () => reject(Error('Storage unavailable'))
  }))
}
export async function checkedCache(id: string, value?: unknown) {
  const db = await database()
  return new Promise<unknown>((resolve, reject) => {
    const tx = db.transaction('models', value === undefined ? 'readonly' : 'readwrite')
    const store = tx.objectStore('models')
    const request =
      value === undefined ? store.get(id) : value === null ? store.delete(id) : store.put(value, id)
    tx.oncomplete = () => resolve(request.result)
    tx.onabort = () => reject(tx.error)
  })
}
