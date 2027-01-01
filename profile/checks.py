"""Offline regression tests, including empty and sparse user calendars."""
import random
import re
from hashlib import sha256
import unittest
from cards import collect, featured, USER, BASE, DEFAULT_PINS
from charts import route, curve
from build import addr, Site
import xml.etree.ElementTree as ET

class ProfileTests(unittest.TestCase):
    def test_path(self):
        rng=random.Random(270)
        for p in range(11):
            for _ in range(20):
                cells={(x,y) for x in range(53) for y in range(7) if rng.random()<p/10}
                seq=route(53,cells)
                self.assertTrue(cells.issubset(seq))
                self.assertEqual(len(seq),len(set(seq)))
                self.assertTrue(all(abs(x-a)+abs(y-b)==1 for (x,y),(a,b) in zip(seq,seq[1:])))
    def test_flat_line(self):
        self.assertNotIn("nan",curve([(0,0),(10,0),(20,0)]))
    def test_public_data(self):
        def item(name,day,fork=False,archived=False,tag=None,pre=False,draft=False):
            date='2026-12-%02dT00:00:00Z'%day
            rel=dict(publishedAt=date,url=BASE+'/'+name+'/releases',tagName=tag,isDraft=draft,isPrerelease=pre) if tag else None
            return dict(name=name,isFork=fork,isArchived=archived,createdAt=date,stargazerCount=2,forkCount=1,
                        latestRelease=rel,url=BASE+'/'+name)
        items=[item('A',1,tag='v1'),item('C',3,tag='v2'),item('B',2,tag='v3',pre=True),
               item('D',4,tag='test',draft=True),item('others',5,True),item(USER,6),item('old',7,archived=True)]
        u=dict(login=USER,repositories=dict(nodes=items,totalCount=len(items)),
               contributionsCollection=dict(contributionCalendar=dict(totalContributions=7,
               weeks=[dict(contributionDays=[dict(date='2026-12-29',contributionCount=7)])])))
        d=collect(u)
        self.assertEqual((d['count'],d['stars'],d['forks'],d['total']),(7,14,7,7))
        self.assertEqual([r[0] for r in d['new']],['D','C','B'])
        self.assertEqual([r[2] for r in d['rel']],['v2','v1'])
        u['repositories']['totalCount']=55
        with self.assertRaises(ValueError): collect(u)
    def test_white_profile(self):
        site=Site()
        data=dict(weeks=[[("2026-12-29",1)]],count=10,stars=4,forks=1,total=1,today="2026-12-29",
                  new=[("test & sample","2026-12-29",BASE+"/test")],rel=[])
        site.build(data)
        markup="\n".join(site.md)
        self.assertIn("prefers-reduced-motion: reduce",markup)
        self.assertIn("overview-mobile-still.svg",markup)
        self.assertEqual(markup.count("project-"),12)
        for name,svg in site.assets.items():
            root=ET.fromstring(svg)
            self.assertFalse(any(node.tag.rsplit("}",1)[-1]=="script" for node in root.iter()))
            self.assertNotIn("#2c2c2e",svg)
            if name in ("overview","overview-mobile"):
                self.assertIn("<animate ",svg)
            else:
                self.assertNotIn("<animate ",svg)
            if name.startswith(("project-", "overview")):
                self.assertIn("#f8fafc",svg)
                self.assertIn('filter="url(#raised)"',svg)
                self.assertIn('filter="url(#well)"',svg)

    def test_featured_order(self):
        expected = ('codex-console', 'Last-Two', 'low-token-agent-skills',
                    'TraceGuard', 'moonprose', 'JDXZX-SimulAgent')
        self.assertEqual(DEFAULT_PINS, expected)
        order = expected[2:] + expected[:2]
        pins = [{"nameWithOwner": f"{USER}/{n}"} for n in order]
        user = {"pinnedItems": {"nodes": pins}}
        self.assertEqual(featured(user), order)
        site = self.render(featured=featured(user))
        cards = re.findall(r'href="https://github.com/Waysyou/([\w-]+)"><picture>', "\n".join(site.md))
        self.assertEqual(tuple(cards[:6]), order)
        self.assertIn("英雄联盟禁选推演", site.assets["project-last-two-sm"])
        self.assertIn("低上下文 Agent 工具", site.assets["project-low-token-agent-skills-sm"])
        self.assertIn("多智能体开发与验收", site.assets["project-codex-console-sm"])
        pins[0] = {"nameWithOwner": "somebody/TraceGuard"}
        self.assertEqual(featured(user), expected)
        pins = [{"nameWithOwner": f"{USER}/{n}"} for n in ('codex-console', 'Last-Two', 'TraceGuard',
                                                               'moonprose', 'JDXZX-SimulAgent', 'rider-rest-stop')]
        self.assertEqual(featured({"pinnedItems": {"nodes": pins}}), expected)
        pins[0] = pins[1]
        self.assertEqual(featured(user), expected)
        pins.pop()
        self.assertEqual(featured(user), expected)

    @staticmethod
    def render(**changes):
        data = dict(weeks=[[("2027-01-01", 1)]], count=1, stars=2, forks=1, total=1,
                    today="2027-01-01", new=[("Last-Two", "2027-01-01", BASE+"/Last-Two")],
                    rel=[("2027-01-01T09:03:52Z", "codex-console", "v2.4.0",
                          BASE+"/codex-console/releases/tag/v2.4.0")])
        data.update(changes)
        site = Site()
        site.build(data)
        return site

    def test_fresh_images_only_when_content_changes(self):
        first = self.render()
        self.assertEqual(first.md, self.render().md)
        links = re.findall(r'(?:src|srcset)="(\./assets/([\w-]+)\.svg\?v=([0-9a-f]{12}))"', "\n".join(first.md))
        self.assertEqual({k for _, k, _ in links}, set(first.assets))
        for url, key, version in links:
            self.assertEqual(url, first.source(key))
            self.assertEqual(version, sha256((first.assets[key]+"\n").encode()).hexdigest()[:12])
        stats = self.render(stars=9)
        release = self.render(rel=[("2027-01-01T10:00:00Z", "codex-console", "v3.0.0",
                                    BASE+"/codex-console/releases/tag/v3.0.0")])
        for key in first.assets:
            self.assertEqual(first.source(key) != stats.source(key), key.startswith("overview"))
            self.assertEqual(first.source(key) != release.source(key), key.startswith("release-"))
        self.assertIn("codex-console/releases/tag/v3.0.0", "\n".join(release.md))

    def test_release_entry_points(self):
        base = {"name":"Last-Two", "url":BASE+"/Last-Two", "isFork":False,
                "isArchived":False, "stargazerCount":0, "forkCount":0,
                "createdAt":"2027-01-01T08:00:00Z"}
        user = dict(login=USER, repositories=dict(nodes=[base],totalCount=1),
                    contributionsCollection=dict(contributionCalendar=dict(totalContributions=1,
                        weeks=[dict(contributionDays=[dict(date="2027-01-01",contributionCount=1)])])))
        for draft, pre, formal in [(True,False,False),(False,True,False),(False,False,True)]:
            base["latestRelease"] = dict(publishedAt="2027-01-01T10:00:00Z", tagName="v1",
                                         url=BASE+"/Last-Two/releases/tag/v1", isDraft=draft,
                                         isPrerelease=pre)
            site = self.render(**collect(user))
            md = "\n".join(site.md)
            self.assertIn("codex-console/releases/latest", md)
            self.assertEqual("Last-Two/releases/latest" in md, formal)
            self.assertEqual("Last-Two/blob/main/docs/CASE_STUDY.md" in md, not formal)
            self.assertEqual("便携版尚未发布" in md, not formal)
            self.assertEqual("Last-Two#open-it" in md, not formal)

    def test_links(self):
        self.assertTrue(addr(BASE).startswith('https://github.com/'))
        with self.assertRaises(ValueError): addr('https://example.org/')

if __name__=='__main__':
    unittest.main(verbosity=2)
