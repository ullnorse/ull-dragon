"""KiKit tabs plugin: tabs on the long (left/right) board edges at chosen distances from the board's
top edge, instead of KiKit's evenly spaced ones. Breaking a tab bends the board next to it, so the tabs
sit beside the stiff module and at the LED row, away from the large 0805 capacitors (C2, C3) and the
0.4 mm pitch magnetometer (U6).

arg: comma separated offsets in mm from the board's top edge, e.g. "8.0,21.3". Tab width comes from
the preset's tabs.hwidth."""
from kikit import substrate
from kikit.annotations import TabAnnotation
from kikit.common import fromMm, shpBBoxLeft, shpBBoxRight
from kikit.plugin import TabsPlugin


class FixedOffsetTabs(TabsPlugin):
    def buildTabAnnotations(self, panel):
        offsets = [fromMm(float(v)) for v in self.userArg.split(',')]
        width = self.preset["tabs"]["hwidth"]
        neighbors = substrate.SubstrateNeighbors(panel.substrates)
        S = substrate.SubstrateNeighbors
        for s in panel.substrates:
            top = s.bounds()[1]
            for query, side, dir in ((S.leftC, shpBBoxLeft, [1, 0]), (S.rightC, shpBBoxRight, [-1, 0])):
                edge = side(s.bounds())
                found = query(neighbors, s)
                intervals = [sec for _, shadow in found for sec in shadow.intervals] or [None]
                for off in offsets:
                    y = top + off
                    if any(sec is None or sec.min + width / 2 <= y <= sec.max - width / 2 for sec in intervals):
                        s.annotations.append(TabAnnotation(None, (edge.x, y), dir, width))
