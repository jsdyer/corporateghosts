import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import regional


class RegionalTests(unittest.TestCase):
    def test_money_uses_jurisdiction_and_keeps_status_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'input'
            columns=['Jurisdication of Incorporation ','Organization Names (Legal and Operating)','MSB Registration Status',
                     'MSB Registration Number','Incorporation Number','Incorporation Date','Date Initial MSB Registration Approval',
                     'MSB Registration Expiry Date','MSB Registration Cessation Date','MSB Registration Revocation Date','Business Address']
            with path.open('w',newline='') as file:
                writer=csv.writer(file)
                writer.writerow(columns)
                for region in ['Federal (Canada)','Provincial or territorial (Canada): Newfoundland and Labrador',
                               'Provincial or Territorial (Canada): Ontario & Manitoba']:
                    writer.writerow([region,'Legal Name: Test, \nOperating Name: Example','Expired','M123','0012','','','','','','PRIVATE'])
            rows,_=regional.money(path)
            self.assertEqual([r[0] for r in rows],['nl','on','mb'])
            self.assertEqual(rows[0][1:3],['Test','Expired'])
            self.assertIn('Operating name Example',rows[0][3])
            self.assertIn('Incorporation number 0012',rows[0][3])
            self.assertNotIn('PRIVATE',str(rows))

    def test_quebec_joins_names_by_neq_and_preserves_earlier_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'input'
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('DomaineValeur.csv','TYP_DOM_VAL,COD_DOM_VAL,VAL_DOM_FRAN\nFORM_JURI,COP,Coopérative\nSTAT_IMMAT,IM,Immatriculée')
                z.writestr('Entreprise.csv','NEQ,COD_FORME_JURI,COD_STAT_IMMAT,DAT_STAT_IMMAT,DAT_IMMAT\n1234567890,COP,IM,,\n1234567891,CIE,IM,,')
                z.writestr('Nom.csv','NEQ,NOM_ASSUJ,NOM_ASSUJ_LANG_ETRNG,STAT_NOM,TYP_NOM_ASSUJ,DAT_INIT_NOM_ASSUJ\n1234567890,Ancien,,A,M,1980\n1234567890,Nouveau,,V,M,1995')
            rows,_=regional.quebec(path)
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0][1],'Nouveau')
            self.assertIn('Ancien',str(rows[0][3]))

    def test_failed_fetch_retains_original_date_and_warns(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(regional.URLS,{'money':'https://example.org'},clear=True), \
                patch.dict(regional.MINIMUM,money=1),patch.object(regional.time,'sleep'):
            root=Path(tmp)
            (root/'data').mkdir()
            prior=dict(source=regional.URLS['money'],count=1,checked='2026-01-02',rows=[['ns','Name','Expired',[]]])
            with patch.object(regional,'SNAPSHOTS',root), patch.object(regional,'urlopen',side_effect=[OSError(),OSError(),io.BytesIO(json.dumps(prior).encode())]), patch('builtins.print'):
                regional.refresh(root)
            item=json.loads((root/'data/regional.json').read_text())['money']
            self.assertTrue(item['retained'])
            self.assertEqual(item['checked'],'2026-01-02')
            self.assertNotIn('rows',item)


    def test_validated_bootstrap_editions_survive_an_unavailable_published_site(self):
        with patch.object(regional,'urlopen',side_effect=OSError()),patch('builtins.print'):
            for key in regional.URLS:
                copy=regional.retained(key,'regional-'+key+'.json')
                self.assertTrue(copy['retained'])
                self.assertGreater(copy['count'],0)
