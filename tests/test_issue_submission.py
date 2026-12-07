import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from scripts import issue_submission as forms
from scripts.build_registry import local_packs
from scripts.validate_registry import read_json

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = read_json(ROOT / 'schema.json')
REPO = 'tritant/SpaghUI-Registry'


def issue(kind='Submit', owner='alice', pid='alice_tools', node='alice_resize', number=7):
    values = (pid, 'Alice Tools', f'https://github.com/{owner}/image-tools', 'Image resizing tools.', 'Image', 'MIT', '0.1.3', f'{node} | Alice Resize', '\n'.join(f'- [X] {s}' for s in forms.CONFIRM))
    return {'number': number, 'state': 'open', 'title': f'[{kind}] Alice Tools', 'user': {'login': owner, 'type': 'User', 'id': 42},
            'body': '\n\n'.join(f'### {k}\n\n{v}' for k,v in zip(forms.FIELDS, values))}


class FormTests(unittest.TestCase):
    def test_submit(self):
        owner, path, pack = forms.proposed(issue(), {}, SCHEMA)
        self.assertEqual((owner, path), ('alice','packs/alice/alice_tools.json'))
        self.assertEqual(pack['nodes'], [{'id':'alice_resize','name':'Alice Resize'}])
        self.assertEqual(pack['author'], 'alice')

    def test_forged_owner(self):
        item = issue(); item['body'] = item['body'].replace('github.com/alice/', 'github.com/bob/')
        with self.assertRaises(ValueError): forms.proposed(item, {}, SCHEMA)

    def test_traversal(self):
        with self.assertRaises(ValueError): forms.proposed(issue(pid='../bob'), {}, SCHEMA)

    def test_reserved_id(self):
        with self.assertRaises(ValueError): forms.proposed(issue(pid='con'), {}, SCHEMA)

    def test_duplicate_node(self):
        _, p, data = forms.proposed(issue(owner='bob', pid='bob_tools'), {}, SCHEMA)
        with self.assertRaisesRegex(ValueError, 'Duplicate node ID'): forms.proposed(issue(), {p:data}, SCHEMA)

    def test_existing_submit(self):
        _,p,data = forms.proposed(issue(),{},SCHEMA)
        with self.assertRaisesRegex(ValueError,'already exists'): forms.proposed(issue(),{p:data},SCHEMA)

    def test_update(self):
        _,p,data = forms.proposed(issue(),{},SCHEMA)
        item = issue('Update'); item['body'] = item['body'].replace('Image resizing tools.', 'New description.')
        self.assertEqual(forms.proposed(item,{p:data},SCHEMA)[2]['description'],'New description.')

    def test_update_other(self):
        _,p,data = forms.proposed(issue(),{},SCHEMA)
        with self.assertRaisesRegex(ValueError, 'not found'): forms.proposed(issue('Update',owner='bob'),{p:data},SCHEMA)

    def test_update_redirect(self):
        _,p,data = forms.proposed(issue(),{},SCHEMA)
        item = issue('Update'); item['body'] = item['body'].replace('/image-tools','/other')
        with self.assertRaisesRegex(ValueError,'transfers'): forms.proposed(item,{p:data},SCHEMA)

    def test_heading_injection(self):
        item=issue(); item['body']=item['body'].replace('Image resizing tools.','Image tools\n### Nodes\nmalicious')
        with self.assertRaises(ValueError): forms.proposed(item,{},SCHEMA)

    def test_missing_confirmation(self):
        item=issue(); item['body']=item['body'].replace('- [X]','- [ ]',1)
        with self.assertRaises(ValueError): forms.proposed(item,{},SCHEMA)

    def test_missing_node_name(self):
        item=issue(); item['body']=item['body'].replace(' | Alice Resize','')
        with self.assertRaises(ValueError): forms.proposed(item,{},SCHEMA)

    def test_wrong_version(self):
        item=issue(); item['body']=item['body'].replace('0.1.3','beta')
        with self.assertRaises(ValueError): forms.proposed(item,{},SCHEMA)

    def test_shell_metacharacters_as_data(self):
        item=issue(); item['body']=item['body'].replace('Image resizing tools.', '$(touch bad) ; echo test')
        self.assertEqual(forms.proposed(item,{},SCHEMA)[2]['description'],'$(touch bad) ; echo test')

    def test_report_not_pack(self):
        item=issue(); item['title']='[Report] bad pack'
        with self.assertRaises(ValueError): forms.proposed(item,{},SCHEMA)

    def test_repo_owner_and_release(self):
        item=issue(); data=forms.proposed(item,{},SCHEMA)[2]
        repo={'private':False,'full_name':'alice/image-tools','owner':{'id':42}}
        release={'draft':False,'prerelease':False,'tag_name':'v1.2.3'}
        def api(path): return release if path.endswith('/latest') else repo
        forms.verify_repository(item,data,api)
        for key,value in [('private',True),('full_name','bob/image-tools'),('owner',{'id':999})]:
            with self.subTest(key=key):
                original=repo[key]; repo[key]=value
                with self.assertRaises(ValueError): forms.verify_repository(item,data,api)
                repo[key]=original
        release['prerelease']=True
        with self.assertRaises(ValueError): forms.verify_repository(item,data,api)


class GitFormTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'checkout'; self.root.mkdir()
        self.remote=Path(self.tmp.name)/'remote.git'
        subprocess.run(['git','init','--bare','-q',str(self.remote)],check=True)
        self.git('init','-q','-b','main'); self.git('config','user.name','Test'); self.git('config','user.email','test@example.invalid')
        (self.root/'schema.json').write_text(json.dumps(SCHEMA)); (self.root/'packs').mkdir(); (self.root/'packs/.gitkeep').touch()
        self.git('add','.'); self.git('commit','-qm','base'); self.base=self.git('rev-parse','HEAD')
        self.git('remote','add','origin',str(self.remote)); self.git('push','-q','origin','main')
        self.item=issue(); self.pr=None; self.statuses=[]; self.comments=[]
        self.addCleanup(patch.stopall)
        patch.object(forms,'ROOT',self.root).start()
        # validate_submission's default cwd was bound when imported; use the actual temp repo.
        original=forms.validate_submission
        patch.object(forms,'validate_submission',side_effect=lambda base,head,author,schema,cwd=None: original(base,head,author,schema,cwd or self.root)).start()
        original_owner=forms.generated_owner
        patch.object(forms,'generated_owner',side_effect=lambda pr,issue,repo,schema,base,head,cwd=None: original_owner(pr,issue,repo,schema,base,head,cwd or self.root)).start()
        patch.object(forms,'api',side_effect=self.api).start()
        patch.object(forms,'verify_repository').start()
        patch.dict(os.environ, {'GITHUB_REPOSITORY':REPO,'GITHUB_SERVER_URL':'https://github.com','GITHUB_RUN_ID':'1'}).start()

    def git(self,*args): return subprocess.check_output(['git',*args],cwd=self.root,text=True,stderr=subprocess.PIPE).strip()
    def head(self): return self.git('ls-remote','--heads','origin','refs/heads/submissions/issue-7').split()[0]
    def api(self,path,method='GET',payload=None):
        if '/statuses/' in path: self.statuses.append((path.rsplit('/',1)[1],payload['state'])); return {}
        if path.endswith('/comments'): self.comments.append(payload['body']); return {}
        if '/issues/7' in path: return copy.deepcopy(self.item)
        if '/pulls?' in path: return [self.current_pr()] if self.pr and self.pr['state']=='open' else []
        if path.endswith('/pulls') and method=='POST':
            self.pr={'number':11,'state':'open','user':{'login':forms.BOT},'head':{'repo':{'full_name':REPO},'ref':'submissions/issue-7'},'base':{'repo':{'full_name':REPO},'ref':'main'}}
            self.assertIn('Closes #7',payload['body']); return self.current_pr()
        if path.endswith('/pulls/11'):
            if method=='PATCH': self.pr['state']=payload['state']
            return self.current_pr()
        raise AssertionError(path)
    def current_pr(self):
        result=copy.deepcopy(self.pr); result['head']['sha']=self.head(); return result
    def reset(self): self.git('checkout','--detach',self.base)
    def test_create_edit_close(self):
        forms.run_issue(7)
        self.assertEqual(self.statuses[-1],(self.head(),'success'))
        self.assertEqual(len(local_packs(self.root)),1)
        self.assertIn('Pull request #11',self.comments[-1])
        old=self.head(); self.reset()
        self.item['body']=self.item['body'].replace('Image resizing tools.','Edited description.')
        forms.run_issue(7); self.assertNotEqual(old,self.head()); self.assertEqual(self.statuses[-1],(self.head(),'success'))
        self.reset(); self.item['body']=self.item['body'].replace(' | Alice Resize','')
        with self.assertRaises(ValueError): forms.run_issue(7)
        self.assertEqual(self.statuses[-1],(self.head(),'failure'))
        self.item['state']='closed'; forms.run_issue(7); self.assertEqual(self.pr['state'],'closed')
    def test_bot_provenance(self):
        forms.run_issue(7); pr=self.current_pr(); head=self.head()
        self.assertEqual(forms.generated_owner(pr,self.item,REPO,SCHEMA,self.base,head),'alice')
        pr['user']['login']='impostor'
        with self.assertRaises(ValueError): forms.generated_owner(pr,self.item,REPO,SCHEMA,self.base,head)
    def test_bot_changed_issue(self):
        forms.run_issue(7); pr=self.current_pr(); head=self.head()
        self.item['body']=self.item['body'].replace('Image resizing tools.','Another description.')
        with self.assertRaisesRegex(ValueError,'does not match'): forms.generated_owner(pr,self.item,REPO,SCHEMA,self.base,head)

if __name__=='__main__': unittest.main()
