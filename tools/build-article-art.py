#!/usr/bin/env python3
"""Draw original editorial artwork for Jekyll posts (Pillow and PyYAML)."""

import argparse
import json
from pathlib import Path
from random import Random
import re

from PIL import Image, ImageDraw, ImageFilter
import yaml


ROOT = Path(__file__).resolve().parent.parent
ASSETS = Path("assets/article-art")
INDEX = ROOT / "_data/article_art.json"
WIDTH, HEIGHT = 1200, 630
SCALE = 2
CREAM = "#f5eee4"
PAPER = "#e6dccd"
INK = "#293232"
EDGE = "#6e7773"
CLAY = "#c2674b"
PALE_CLAY = "#e6a489"
GREEN = "#58716a"
PALE_GREEN = "#9cae9f"
GOLD = "#b48a55"
WHITE = "#fffbef"


class Illustration:
    def __init__(self, slug):
        self.random = Random(slug)
        self.image = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), CREAM)
        self.pen = ImageDraw.Draw(self.image)
        self.background()

    @staticmethod
    def point(p):
        return tuple(round(v * SCALE) for v in p)

    def poly(self, points, fill, outline=None, width=1):
        self.pen.polygon([self.point(p) for p in points], fill, outline, width * SCALE)

    def line(self, points, fill, width=2):
        self.pen.line([self.point(p) for p in points], fill, width * SCALE, joint="curve")

    def rect(self, x, y, w, h, fill, outline=None, radius=0, width=1):
        self.pen.rounded_rectangle(
            [self.point((x, y)), self.point((x + w, y + h))],
            radius * SCALE, fill, outline, width * SCALE,
        )

    def dot(self, x, y, r, fill, outline=None):
        self.pen.ellipse(
            [self.point((x-r, y-r)), self.point((x+r, y+r))],
            fill, outline, SCALE,
        )

    def arrow(self, x, y, end, color=CLAY):
        self.line([(x, y), (end - 9, y)], color, 3)
        self.poly([(end - 13, y - 7), (end, y), (end - 13, y + 7)], color)

    def background(self):
        self.rect(0, 0, WIDTH, HEIGHT, "#f2e8da")
        self.rect(41, 40, 1118, 550, CREAM, "#d4c8b9", 20)
        x0 = self.random.randint(240, 960)
        rings = Image.new("RGBA", self.image.size)
        shadow = ImageDraw.Draw(rings)
        shadow.ellipse((*self.point((x0-345, 85)), *self.point((x0+345, 520))), "#e3af8990")
        self.image.paste(WHITE, (0, 0, WIDTH*SCALE, HEIGHT*SCALE), rings.getchannel("A").filter(ImageFilter.GaussianBlur(125)))
        for y in range(76, 568, 22):
            for x in range(73, 1136, 22):
                self.dot(x + (y % 44)//2, y, 0.72, "#d6cbbc")
        for x in (67, 1133):
            for y in (65, 565):
                self.line([(x - 9, y), (x + 9, y)], GOLD, 1)
                self.line([(x, y - 9), (x, y + 9)], GOLD, 1)

    def panel(self, x, y, w, h, dark=False):
        self.rect(x+8, y+12, w, h, "#d7cbbb", radius=13)
        self.rect(x, y, w, h, INK if dark else "#f9f3e8", EDGE if dark else "#c9baaa", 13, 2)

    def tray(self, x, y, w, rows=4, muted=False, hot=0):
        shift, rise, step = round(w * .22), round(w * .115), max(16, round(w * .107))
        deep = rows * step
        self.poly([(x+14, y+deep+16), (x+w+15, y+deep+16),
                   (x+w+shift+15, y+deep-rise+16), (x+shift+15, y+deep-rise+16)], "#dacdbe")
        self.poly([(x, y), (x+w, y), (x+w+shift, y-rise), (x+shift, y-rise)], "#c1c1ad" if muted else PALE_GREEN, EDGE, 2)
        self.poly([(x+w, y), (x+w+shift, y-rise), (x+w+shift, y-rise+deep), (x+w, y+deep)], "#737e77" if muted else "#354b47", EDGE, 2)
        for row in range(rows):
            h = y + row * step
            self.rect(x, h, w, step-2, "#78807a" if muted else INK, EDGE, 3)
            self.dot(x+11, h+step/2-1, 3, PALE_CLAY if row==hot else PALE_GREEN)
            for bay in range(5):
                v = x+w*(.13+bay*.17)
                self.rect(v, h+step*.24, w*.133, step*.43, CLAY if row==hot and bay==2 and not muted else "#646f6a", radius=3)
            self.line([(x+w+5, h+step-2), (x+w+shift-3, h+step-rise+3)], "#809085", 1)

    def chip(self, x, y, size, active=True):
        unit = size / 10
        face = GREEN if active else "#858b78"
        self.rect(x+6, y+9, size, size, "#d6c8b9", radius=12)
        for i in range(1, 10):
            pos = i * unit
            for xx, yy, ww, hh in [(x+pos-2, y-13, 4, 15), (x+pos-2, y+size-2, 4, 15),
                                  (x-13, y+pos-2, 15, 4), (x+size-2, y+pos-2, 15, 4)]:
                self.rect(xx, yy, ww, hh, GOLD, radius=1)
        self.rect(x, y, size, size, INK, radius=9)
        self.rect(x+size*.13, y+size*.13, size*.74, size*.74, face, "#a9b3a5", 7)
        for row in range(3):
            for col in range(3):
                self.rect(x+size*(.21+col*.205), y+size*(.21+row*.205), size*.165, size*.165,
                          PALE_CLAY if active and row==col else "#b6c1ad", radius=3)

    def storage(self, rebuild=False, protect=False):
        self.panel(120, 145, 960, 340)
        centers = [299, 575, 850]
        for i, cx in enumerate(centers):
            self.line([(cx, 331), (cx, 411)], CLAY if rebuild else GREEN, 3)
            self.tray(cx-110, 248 + (14 if i == 1 else 0), 180,
                      self.random.choice([4, 5, 6]), rebuild and i==1, self.random.randrange(4))
        self.line([(centers[0], 410), (centers[-1], 410)], CLAY if rebuild else GREEN, 4)
        for x in centers:
            self.dot(x, 410, 5, WHITE, CLAY if rebuild else GREEN)
        if rebuild:
            for x in (398, 715):
                self.arrow(x-33, 410, x+33)
            self.dot(576, 217, 19, "#f5d8c9", CLAY)
            self.line([(568, 209), (584, 225)], CLAY, 4)
            self.line([(584, 209), (568, 225)], CLAY, 4)
        if protect:
            for i, x in enumerate(centers):
                self.rect(x-13, 187, 26, 24, PALE_GREEN if i%2==0 else PALE_CLAY, radius=4)

    def fabric(self):
        self.panel(141, 133, 918, 363, True)
        n = self.random.choice([4, 5, 6])
        middle = [306, 502, 698, 894]
        spacing = self.random.randint(580, 710)
        active_layer = self.random.choice((217, 403))
        for row in (217, 403):
            shift = self.random.randint(-38, 38)
            end = [600 - spacing/2 + shift + v * spacing/(n-1) for v in range(n)]
            for j, x in enumerate(end):
                for offset in (0, 1):
                    m = middle[(j+offset) % len(middle)]
                    color = "#9cad9d" if row==active_layer and offset==0 else "#65766d"
                    self.line([(x, row), (x, row+(313-row)*.36), (m, 313)], color, 2)
                self.rect(x-18, row-9, 36, 18, PALE_GREEN, radius=3)
        hot = self.random.randrange(4)
        for i, x in enumerate(middle):
            self.rect(x-33, 295, 66, 36, CLAY if i==hot else "#bfc8b4", radius=6)
            for j in range(4):
                self.dot(x-18+j*12, 313, 2, "#3b5049")
        x = middle[hot]
        self.dot(x, 271, 4, PALE_CLAY)

    def queue(self, replay=False):
        panels = [(151, 155, 418, 320), (631, 155, 418, 320)] if replay else [(192, 138, 816, 354)]
        for k, (x, y, w, h) in enumerate(panels):
            self.panel(x, y, w, h, dark=k==1)
            unit = (w-86) / 11
            for i in range(12):
                u = x+47+i*unit
                self.line([(u, y+63), (u, y+h-40)], "#67736f" if k else "#d8cbbe", 1)
                self.dot(u, y+h-32, 1.7, PALE_GREEN if k else GREEN)
            chosen = [(1, 2), (3, 2), (6, 4), (2, 2), (4, 4), (8, 2)]
            for row in range(4):
                self.line([(x+35, y+104+row*48), (x+w-34, y+104+row*48)], "#66756f" if k else "#d6c8b8", 1)
                for j in range(2):
                    if replay:
                        start, length = chosen[(row+j*2+k) % len(chosen)]
                        if j:
                            start, length = min(9, start+length+1), 1
                    else:
                        start, length = (row%3 if j==0 else 6+row%2), self.random.choice([2, 3, 4])
                    self.rect(x+47+start*unit, y+86+row*48, unit*length-3, 20,
                              CLAY if (row+k)%3==1 else PALE_GREEN if k else GREEN, radius=4)
            check = x+47+unit*(7 if k else self.random.choice([4, 6, 8]))
            self.line([(check, y+53), (check, y+h-45)], PALE_CLAY if k else CLAY, 3)
        if replay:
            self.arrow(579, 311, 621)

    def accelerator(self):
        self.panel(174, 122, 852, 385)
        cx = self.random.randint(530, 670)
        size = self.random.choice([136, 153, 169])
        for i in range(6):
            p = 178+i*51
            self.line([(287, p), (390, p), (cx-71, 315)], "#92a39a", 2)
            self.line([(913, p), (817, p), (cx+71, 315)], "#92a39a", 2)
        self.chip(cx-size/2, 315-size/2, size)
        for x in (245, 900):
            active_bank = self.random.choice((185, 272, 359))
            for y in (185, 272, 359):
                self.rect(x-17, y, 63, 54, GREEN if y==active_bank else PAPER, EDGE, 5)
                for u in range(4):
                    self.rect(x-10+u*13, y+9, 6, 34, WHITE if y==active_bank else "#aea896", radius=2)

    def benchmark(self):
        x, y, w, h = 197, 139, 806, 352
        self.panel(x, y, w, h, dark=True)
        floor = y+h-61
        for i in range(6):
            iy = floor-i*47
            self.line([(x+72, iy), (x+w-76, iy)], "#4f5e58", 1)
        points = []
        for i in range(12):
            px = x+105+i*52
            height = self.random.randrange(47, 233)
            self.rect(px, floor-height, 22, height, CLAY if i in (6,7) else "#8fa396", radius=4)
            points.append((px+11, floor-height-16))
        self.line(points, PALE_CLAY, 3)
        for px, py in points:
            self.dot(px, py, 3.5, WHITE)

    def workflow(self, recovery=False):
        self.panel(138, 148, 924, 335)
        count = self.random.choice([4, 5, 6])
        nodes = [231 + k*738/(count-1) for k in range(count)]
        lanes = self.random.sample([241, 270, 311, 356, 378, 409], count)
        for i, (x, y) in enumerate(zip(nodes, lanes)):
            if i:
                last = nodes[i-1]
                self.line([(last+32, lanes[i-1]), ((last+x)/2, lanes[i-1]), ((last+x)/2, y), (x-33, y)],
                          CLAY if recovery else GREEN, 3)
            self.rect(x-30, y-26, 60, 52, CLAY if i==count//2 else INK, radius=8)
            for v in (-10, 0, 10):
                self.line([(x-15, y+v), (x+15 if v==0 else x+7, y+v)], WHITE, 2)
        if recovery:
            a, b = nodes[1], nodes[-2]
            self.line([(a, lanes[1]-27), (a, 199), (b, 199), (b, lanes[-2]-28)], CLAY, 2)
            self.dot(a, 199, 5, PALE_CLAY, CLAY)
            self.dot(b, 199, 5, PALE_CLAY, CLAY)

    def operations(self):
        self.panel(164, 131, 872, 370, True)
        slots = self.random.sample([245, 383, 521, 659, 797], 5)
        for i, x in enumerate(slots):
            up = 239 if i%2 else 313
            self.tray(x, up, 104, 3+self.random.randrange(2), i==4, i%3)
            self.dot(x+46, up-38, 5, PALE_CLAY if i%2 else PALE_GREEN)
        self.line([(219, 431), (979, 431)], "#a9b5a6", 1)
        for v in range(10):
            self.dot(272+v*73, 456, 3, CLAY if v in (1, 5) else PALE_GREEN)

    def digital_twin(self):
        self.panel(134, 149, 426, 331)
        self.panel(640, 149, 426, 331, True)
        for x, y in ((205, 251), (316, 282), (427, 313)):
            self.tray(x, y, 75, 4)
            for left in (x + 506, x + 564):
                self.line([(left, y), (left, y + 65)], PALE_GREEN, 2)
            self.line([(x + 506, y + 65), (x + 564, y + 65), (x + 580, y + 54),
                       (x + 580, y - 11), (x + 522, y - 11), (x + 506, y), (x + 564, y),
                       (x + 580, y - 11)], PALE_GREEN, 2)
            for row in (17, 34, 51):
                self.line([(x + 506, y + row), (x + 564, y + row),
                           (x + 580, y + row - 11)], "#82968a", 2)
        self.arrow(573, 311, 627)
        self.dot(940, 410, 17, "#3e524b", PALE_GREEN)
        self.line([(932, 410), (938, 416), (949, 403)], PALE_CLAY, 3)

    def protection(self, detection=False):
        self.panel(172, 127, 856, 378, True)
        middle = self.random.randint(520, 680)
        for radius in (70, 113, 155):
            self.dot(middle, 315, radius, None, "#8e9d90")
        self.line([(middle-158, 315), (middle+158, 315)], "#64736b", 1)
        self.line([(middle, 158), (middle, 472)], "#64736b", 1)
        if detection:
            for n in range(7):
                self.dot(middle+self.random.randrange(-103, 107), 315+self.random.randrange(-98, 98),
                         4+n%4, PALE_CLAY if n%3==0 else PALE_GREEN)
            self.line([(middle, 315),(middle+107, 209)], PALE_CLAY, 3)
        else:
            self.poly([(middle, 240), (middle+59, 267), (middle+49, 337), (middle, 385),
                       (middle-49, 337), (middle-59, 267)], GREEN, PALE_GREEN, 2)
            self.line([(middle-25, 311), (middle-6, 330), (middle+28, 291)], PALE_CLAY, 5)
        for y in (231, 394):
            for x in (223, 900):
                self.rect(x, y, 68, 19, "#728478", radius=4)
                self.rect(x, y+24, 42, 7, "#a6b2a5", radius=2)

    def save(self, path):
        self.image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).save(
            path, "JPEG", quality=82, optimize=True, progressive=True,
        )


# Prefer specific article subjects over cross-cutting categories such as HPC.
TOPICS = (
    ("storage-rebuild", r"rebuild.*stor|buddy-mirror|failback"),
    ("queue-replay", r"replay-the-queue"),
    ("storage-protection", r"snapshot|snap-to|object-lock|filesystem.*acl|smartlock"),
    ("detection", r"sensor|suricata|zeek|snort|wazuh|detection|telemetry|prometheus|counters"),
    ("protection", r"security|audit-evidence|authentic|kerberos|identity-acl|openscap|bastion|token-lifecycle|selinux|offboarding|vault|kms"),
    ("recovery", r"recovery|recover|failover|checkpoint|eviction|requeue|reimage"),
    ("queue", r"schedul|job-arrays|slurm.*(?:pending|admission|efficiency|cgroup|failure)|job-by-job|kueue|time-limit"),
    ("fabric", r"diagnose-dns-resolver|fabric|rdma|infiniband|multirail|multihomed|switch|qfx|connectx|roce|spectrum-x|opensm|optical|osu-micro|collective|pci.*link|work.*wan|mpi"),
    ("storage", r"storage|lustre|gpfs|isilon|powerscale|nvme|nfs|beegfs|filesystem|quota|data-movement|nconnect|egress"),
    ("benchmark", r"benchmarks|benchmarking|benchmark-the|compression|measur|validation.*(?:result|scientific)|throughput|mfu|scientific|progress-estimates|amd-uprof|intel-vtune"),
    ("accelerator", r"nvidia|amd|accelerator|gpu|compute-sanitizer|oneapi|nvlink|cuda|rocm|helio|nsight|lora"),
    ("workflow", r"prefill|decode|training|inference|pipeline|dataset|partitio|dataloader|streaming|cache|model|data|environment-modules"),
)

CATEGORY_TOPICS = {
    "Detection": "detection",
    "Identity": "protection",
    "Storage security": "storage-protection",
    "Recovery": "recovery",
    "Storage": "storage",
    "Parallel Storage": "storage",
    "Fabric": "fabric",
    "Networking": "fabric",
    "Benchmarking": "benchmark",
    "AI Infrastructure": "accelerator",
    "GPU Infrastructure": "accelerator",
    "Data Infrastructure": "workflow",
    "Genomics": "workflow",
}

ALT = {
    "storage": "Illustration of three linked flash storage servers.",
    "storage-rebuild": "Illustration of storage repair traffic between the surviving servers after a chassis goes offline.",
    "storage-protection": "Illustration of protected data copies across linked storage servers.",
    "fabric": "Illustration of a two-tier network fabric with several paths between endpoints.",
    "queue": "Illustration of jobs occupying different windows on a scheduling grid.",
    "queue-replay": "Illustration comparing an original job schedule with a replayed schedule and a shifted reservation boundary.",
    "accelerator": "Illustration of a processor connected to banks of supporting components.",
    "benchmark": "Abstract benchmark illustration with bars and a measurement trace.",
    "workflow": "Illustration of work moving through connected stages of a pipeline.",
    "recovery": "Illustration of a recovery path bypassing an interrupted stage in a workflow.",
    "operations": "Illustration of a row of server systems with status indicators.",
    "digital_twin": "Illustration comparing physical server racks with a digital model checked against the installation.",
    "protection": "Illustration of a protective boundary around a computing system.",
    "detection": "Illustration of a monitoring display tracking activity across a system.",
}


# Commissioned analysis covers can lead with the article's argument.
ANALYSIS_TOPICS = {
    "benchmark-the-workflow-before-picking-an-inference-engine": "benchmark",
    "benchmark-mpi-placement-before-buying-more-cores": "fabric",
    "buy-gpu-capacity-your-jobs-can-use": "queue",
    "commission-modular-ai-capacity-job-by-job": "operations",
    "make-accelerator-ports-prove-what-they-support": "accelerator",
    "make-the-digital-twin-an-acceptance-artifact": "digital_twin",
    "put-cold-starts-in-the-inference-capacity-plan": "workflow",
    "rehearse-gpu-cluster-operations-before-delivery": "operations",
    "test-the-failure-boundary-of-shared-inference-memory": "recovery",
    "time-the-first-recovered-step": "recovery",
}


def choose_topic(slug, category):
    if slug in ANALYSIS_TOPICS:
        return ANALYSIS_TOPICS[slug]
    return next((kind for kind, pattern in TOPICS if re.search(pattern, slug)),
                CATEGORY_TOPICS.get(category, "operations"))


def build(slug, topic):
    art = Illustration(slug)
    if topic.startswith("storage"):
        art.storage(rebuild=topic == "storage-rebuild", protect=topic == "storage-protection")
    elif topic.startswith("queue"):
        art.queue(replay=topic == "queue-replay")
    elif topic in ("protection", "detection"):
        art.protection(detection=topic == "detection")
    elif topic in ("workflow", "recovery"):
        art.workflow(recovery=topic == "recovery")
    else:
        getattr(art, topic)()
    path = ASSETS / (slug + ".jpg")
    art.save(ROOT / path)
    return {"src": "/" + path.as_posix(), "alt": ALT[topic]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--post", metavar="SLUG", help="Redraw one existing article and update its index entry")
    args = parser.parse_args()
    (ROOT / ASSETS).mkdir(parents=True, exist_ok=True)
    covers = json.loads(INDEX.read_text()) if INDEX.is_file() else {}
    if not args.post or "default" not in covers:
        covers["default"] = build("default", "operations")
    matched = 0
    for post in sorted((ROOT / "_posts").iterdir()):
        if post.suffix not in (".md", ".markdown", ".html"):
            continue
        slug = post.stem[11:]
        if args.post and slug != args.post:
            continue
        _, header, _ = post.read_text().split("---\n", 2)
        front = yaml.safe_load(header)
        covers[slug] = build(slug, choose_topic(slug, front.get("category")))
        matched += 1
    if not matched:
        parser.error("No matching articles")
    INDEX.write_text(json.dumps(covers, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"Rendered {matched} article covers at {WIDTH} × {HEIGHT}.")


if __name__ == "__main__":
    main()
