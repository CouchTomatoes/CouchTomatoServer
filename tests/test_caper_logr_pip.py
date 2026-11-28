"""caper (scene-name parser behind matcher.parse) runs on the pip `Logr` package; libs/logr was removed."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'libs'))

import logr
from caper import Caper


class CaperLogrPipTest(unittest.TestCase):

    def test_pip_logr_is_used(self):
        self.assertNotIn(os.sep + 'libs' + os.sep, logr.__file__)

    def test_scene_name_parses(self):
        chain = Caper().parse('The.Matrix.1999.1080p.BluRay.x264-SPARKS', 'scene').chains[0]
        self.assertEqual([str(x) for x in chain.info['group']], ['SPARKS'])
        self.assertEqual([str(x) for x in chain.info['show_name']], ['The', 'Matrix', '1999'])
        video = [dict(v) for v in chain.info['video']]
        self.assertEqual(video, [{'resolution': '1080p'}, {'source': 'BluRay'}, {'codec': 'x264'}])


if __name__ == '__main__':
    unittest.main()
