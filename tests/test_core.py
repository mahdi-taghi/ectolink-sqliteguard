import tempfile,sqlite3,unittest,json
from contextlib import closing
from pathlib import Path
from ectolink_sqliteguard import backup,restore,verify
class Tests(unittest.TestCase):
    def test_roundtrip_wal(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);src=p/'live.db';db=sqlite3.connect(src);db.execute('pragma journal_mode=WAL');db.execute('create table t(x)');db.execute('insert into t values(1)');db.commit();db.execute('insert into t values(2)')
            try:
                backup(src,p/'snapshot');self.assertEqual(verify(p/'snapshot')['integrity'],'ok');restore(p/'snapshot',p/'restored.db');c=sqlite3.connect(p/'restored.db');self.assertEqual(c.execute('select * from t').fetchall(),[(1,)]);c.close();self.assertEqual(db.execute('select * from t').fetchall(),[(1,),(2,)])
            finally:db.rollback();db.close()

    def test_roundtrip_with_unicode_and_spaces(self):
        with tempfile.TemporaryDirectory() as t:
            src = Path(t) / "café inventory.db"
            snapshot = Path(t) / "保存 copy"
            restored = Path(t) / "restored 庫.db"
            rows = [(1, "pear"), (2, "apple")]
            with closing(sqlite3.connect(src)) as db:
                db.execute("CREATE TABLE fruit (id INTEGER PRIMARY KEY, name TEXT)")
                db.executemany("INSERT INTO fruit VALUES (?, ?)", rows)
                db.commit()

            backup(src, snapshot)
            self.assertRaises(FileExistsError, backup, src, snapshot)
            self.assertEqual(verify(snapshot)["integrity"], "ok")
            restore(snapshot, restored)
            query = "SELECT id, name FROM fruit ORDER BY id"
            with closing(sqlite3.connect(restored)) as db:
                self.assertEqual(db.execute(query).fetchall(), rows)
                db.execute("INSERT INTO fruit VALUES (3, 'plum')")
                db.commit()

            self.assertRaises(FileExistsError, restore, snapshot, restored)
            with closing(sqlite3.connect(restored)) as db:
                self.assertEqual(db.execute(query).fetchall(), rows + [(3, "plum")])

    def test_tamper_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);src=p/'live.db';db=sqlite3.connect(src);db.execute('create table t(x)');db.close();backup(src,p/'snap');self.assertRaises(FileExistsError,backup,src,p/'snap');out=p/'out';out.write_text('keep');self.assertRaises(FileExistsError,restore,p/'snap',out);self.assertEqual(out.read_text(),'keep');d=p/'snap'/'database.sqlite3';d.write_bytes(d.read_bytes()+b'bad');self.assertRaises(ValueError,verify,p/'snap');self.assertRaises(ValueError,restore,p/'snap',p/'new');self.assertFalse((p/'new').exists())
    def test_invalid_source(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/'bad';a.write_text('not sqlite');with_error=False
            try:backup(a,p/'snap')
            except (ValueError,sqlite3.DatabaseError):with_error=True
            self.assertTrue(with_error);self.assertFalse((p/'snap').exists())
    def test_restore_refuses_stale_sidecar(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/'live.db';c=sqlite3.connect(a);c.execute('create table t(x)');c.close();backup(a,p/'snap');side=p/'out.db-wal';side.write_bytes(b'stale');self.assertRaises(FileExistsError,restore,p/'snap',p/'out.db');self.assertFalse((p/'out.db').exists());self.assertEqual(side.read_bytes(),b'stale')

    def test_incomplete_snapshot_preserved_without_manifest(self):
        with tempfile.TemporaryDirectory() as t:
            snapshot = Path(t) / "incomplete"
            snapshot.mkdir()
            database = snapshot / "database.sqlite3"
            with closing(sqlite3.connect(database)) as db:
                db.execute("CREATE TABLE fruit (name TEXT)")
            before = database.read_bytes()
            destination = Path(t) / "restored.db"

            with self.assertRaisesRegex(ValueError, "Regular file required"):
                verify(snapshot)
            with self.assertRaisesRegex(ValueError, "Regular file required"):
                restore(snapshot, destination)

            self.assertFalse(destination.exists())
            self.assertFalse((snapshot / "manifest.json").exists())
            self.assertEqual(database.read_bytes(), before)

    def test_duplicate_manifest_key_refused(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/'live.db';c=sqlite3.connect(a);c.execute('create table t(x)');c.close();backup(a,p/'snap')
            m=p/'snap'/'manifest.json';m.write_text(m.read_text()[:-1]+', "format":1}',encoding='utf8')
            self.assertRaises(ValueError,verify,p/'snap')
    def test_bool_manifest_format_refused(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/'live.db';c=sqlite3.connect(a);c.execute('create table t(x)');c.close();backup(a,p/'snap')
            m=p/'snap'/'manifest.json';r=json.loads(m.read_text());r['format']=True;m.write_text(json.dumps(r),encoding='utf8')
            self.assertRaises(ValueError,verify,p/'snap')
    def test_corrupt_snapshot_with_matching_digest_refused(self):
        from ectolink_sqliteguard import digest
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/'live.db';c=sqlite3.connect(a);c.execute('create table t(x)');c.close();backup(a,p/'snap')
            f=p/'snap'/'database.sqlite3';f.write_bytes(b'not a database');m=p/'snap'/'manifest.json';r=json.loads(m.read_text());r['file']=digest(f);m.write_text(json.dumps(r),encoding='utf8')
            with self.assertRaises((ValueError,sqlite3.DatabaseError)):restore(p/'snap',p/'out.db')
            self.assertFalse((p/'out.db').exists())
    def test_failed_manifest_publication_rolls_back(self):
        from unittest.mock import patch
        import os,errno
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/'live.db';c=sqlite3.connect(a);c.execute('create table t(x)');c.close();original=a.read_bytes();real=os.link
            def fail_manifest(src,dst):
                if Path(dst).name=='manifest.json':raise OSError(errno.ENOSPC,'injected publication failure')
                return real(src,dst)
            with patch('ectolink_sqliteguard.os.link',side_effect=fail_manifest):
                self.assertRaises(OSError,backup,a,p/'snap')
            self.assertFalse((p/'snap').exists());self.assertEqual(a.read_bytes(),original)
    def test_failed_restore_publication_keeps_snapshot(self):
        from unittest.mock import patch
        import errno
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/'live.db';c=sqlite3.connect(a);c.execute('create table t(x)');c.close();m=backup(a,p/'snap')
            with patch('ectolink_sqliteguard.os.link',side_effect=OSError(errno.ENOSPC,'injected failure')):self.assertRaises(OSError,restore,p/'snap',p/'out.db')
            self.assertFalse((p/'out.db').exists());self.assertEqual(verify(p/'snap'),m)
    def test_busy_source_does_not_publish(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/'live.db';c=sqlite3.connect(a);c.execute('create table t(x)');c.commit();c.execute('begin exclusive')
            try:
                with self.assertRaises((sqlite3.Error,TimeoutError)):backup(a,p/'snap')
                self.assertFalse((p/'snap').exists())
            finally:c.rollback();c.close()
