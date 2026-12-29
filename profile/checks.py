"""Offline regression tests, including empty and sparse user calendars."""
import random
import unittest
from cards import collect, USER, BASE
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

    def test_links(self):
        self.assertTrue(addr(BASE).startswith('https://github.com/'))
        with self.assertRaises(ValueError): addr('https://example.org/')

if __name__=='__main__':
    unittest.main(verbosity=2)
