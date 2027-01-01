"""Integration tests with locally provided ROMs; no game data is redistributed."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('import_assets',ROOT/'tools/release/import_assets.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class EasySetupManifest(unittest.TestCase):
    def test_both_file_pickers_offer_archives_and_check_the_rom_inside(self):
        manifest = json.loads((ROOT/'recomplauncher.json').read_text(encoding='utf-8'))
        self.assertEqual([item['id'] for item in manifest['inputs']], ['game', 'sculptor'])
        for item in manifest['inputs']:
            with self.subTest(item=item['id']):
                extensions = {ext for fmt in item['formats'] if fmt['type'] == 'file'
                              for ext in fmt['extensions']}
                self.assertTrue({'z64', 'v64', 'n64', 'c64', 'c', 'zip'} <= extensions)
                # A literal ".zip" in the label tells RecompLauncher to skip unpacking.
                self.assertNotIn('.zip', item['label'].lower())
                self.assertIn('n64_id', item['check'])
                self.assertTrue(item['dumps'])

@unittest.skipUnless((ROOT/'probe-output/base.z64').exists() and (ROOT/'probe-output/sc.z64').exists() and (ROOT/'generated/release-decoder/font-decoder').exists(),'Requires both local ROMs and generated decoder')
class ReleaseIntegration(unittest.TestCase):
    def setUp(self):
        work=ROOT/'local/tests/release-import';work.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix='clay release paths ',dir=work)
        self.root=Path(self.temp.name);(self.root/'bin').mkdir()
        shutil.copy2(ROOT/'generated/release-decoder/font-decoder',self.root/'bin/font-decoder')
    def tearDown(self):self.temp.cleanup()
    def test_easy_setup_from_archives_and_repair_from_retained_roms(self):
        prepare = json.loads((ROOT/'recomplauncher.json').read_text(encoding='utf-8'))['prepare']
        data = self.root/'recompdata'
        env = dict(os.environ, RECOMPLAUNCHER='1', RECOMPLAUNCHER_DATA=str(data))
        def run(*args):
            return subprocess.run([sys.executable, module.__file__, '--root', self.root, *args],
                                  cwd=self.root, env=env, text=True, capture_output=True)

        game = self.root/'Clay Fighter 63.zip'
        sculptor = self.root/"Sculptor's Cut.zip"
        for archive, rom in [(game, 'base.z64'), (sculptor, 'sc.z64')]:
            with zipfile.ZipFile(archive, 'w') as output:
                output.write(ROOT/'probe-output'/rom, 'folder/'+rom)
        script, *args = prepare['args']
        self.assertEqual(script, '{install}/tools/release/import_assets.py')
        args = [arg.replace('{input:game}', str(game)).replace('{input:sculptor}', str(sculptor))
                for arg in args]
        wrong = run(*(arg.replace(str(sculptor), str(game)) for arg in args))
        self.assertEqual(wrong.returncode, 2, wrong)
        self.assertIn('wrong-input sculptor', wrong.stdout)
        self.assertFalse((data/'imported/manifest.json').exists())
        result = run(*args)
        self.assertEqual(result.returncode, 0, result)
        done = {Path(path.replace('{data}', str(data))) for path in prepare['done']}
        self.assertEqual(done, set((data/'imported').iterdir()))
        game.unlink()
        sculptor.unlink()
        (data/'imported/bios.bin').unlink()
        repaired = run('--prepare')
        self.assertEqual(repaired.returncode, 0, repaired)
        self.assertTrue(all(path.is_file() for path in done))

    def test_one_rom_and_duplicate_rom_rejected_before_writes(self):
        for paths in [[ROOT/'probe-output/base.z64'],[ROOT/'probe-output/base.z64']*2]:
            with self.assertRaisesRegex(ValueError,'Both different USA ROMs'):module.install(self.root,paths)
            self.assertFalse((self.root/'probe-output').exists())
    def test_wrong_rom_rejected_before_writes(self):
        bad=self.root/'bad.z64';bad.write_bytes(bytes.fromhex('80371240')+bytes(12))
        with self.assertRaisesRegex(ValueError,'Unsupported ROM'):module.install(self.root,[bad,ROOT/'probe-output/sc.z64'])
        self.assertFalse((self.root/'probe-output').exists())
    def test_reversed_order_matches_final_private_assets_and_detects_corruption(self):
        module.install(self.root,[ROOT/'probe-output/sc.z64',ROOT/'probe-output/base.z64'])
        self.assertTrue(module.installed(self.root))
        for name in ['local/sc_bios/bios.bin','local/sc_roster/asset-image-roster.z64']:
            self.assertEqual((self.root/name).read_bytes(),(ROOT/name).read_bytes())
        (self.root/'local/sc_bios/bios.bin').write_bytes(b'broken')
        self.assertFalse(module.installed(self.root))
        self.assertTrue((self.root/'ClayFighter 64.desktop').exists())

if __name__=='__main__':unittest.main()
