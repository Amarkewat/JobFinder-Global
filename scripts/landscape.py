"""Rebuild the original responsive landscape with python scripts/landscape.py."""
from pathlib import Path
from random import Random
from math import sin

rng = Random(514)
out = []
add = out.append
add('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 570" preserveAspectRatio="none">
<defs>
<linearGradient id="sky" x2="0" y2="1">
<stop stop-color="#d9ecff"/><stop offset=".36" stop-color="#fff3e8"/><stop offset=".62" stop-color="#ffdeba"/><stop offset="1" stop-color="#f7a68f"/>
</linearGradient>
<radialGradient id="light"><stop stop-color="#fff9dd"/><stop offset="1" stop-color="#fff5cd" stop-opacity="0"/></radialGradient>
<linearGradient id="lake" x2="0" y2="1"><stop stop-color="#ffe1be"/><stop offset=".42" stop-color="#f9c4ad"/><stop offset="1" stop-color="#92afc4"/></linearGradient>
<linearGradient id="balloon" x2=".87" y2=".5"><stop stop-color="#ffad56"/><stop offset=".45" stop-color="#ff7037"/><stop offset="1" stop-color="#c54223"/></linearGradient>
<linearGradient id="stripe" x2="1" y2=".2"><stop stop-color="#fff9cf"/><stop offset="1" stop-color="#ffc28c"/></linearGradient>
<linearGradient id="mist" x2="0" y2="1"><stop stop-color="#ffdec1" stop-opacity="0"/><stop offset="1" stop-color="#ffd3ba" stop-opacity=".68"/></linearGradient>
<g id="air">
<path d="M-6 33l3 10m9-10L3 43M0 33v10" stroke="#7e4932" stroke-width=".9"/>
<path d="M-4.5 41h9l-1 6h-7Z" fill="#78402c"/>
<path d="M-6 35C-9 26-33 12-33-10C-33-29-18-42 0-42S33-29 33-10C33 12 9 26 6 35Z" fill="url(#balloon)"/>
<path d="M-6 34C-10 20-46-22-7-41C-31-25-15 10-4 34ZM-2 34C-10 2-15-33 0-42C8-29 7 9 1 34ZM4 34C14 8 25-24 6-41C41-21 14 11 6 34Z" fill="url(#stripe)"/>
<path d="M-7 33h14l-2 4H-5Z" fill="#ab4325"/>
<path d="M-33-12Q-32 7-6 35H6Q28 11 33-8Q25 10-1 11Q-21 12-33-12" fill="#852912" opacity=".12"/>
</g>
<path id="bird" d="M-12-3Q-3-3 0 2Q4-5 13-6Q4-2 0 5Q-5-1-12-3"/>
''')
for variant in range(4):
    path = ['M-1 0L-1-94L0-100L1-94L1 0']
    for side in (-1,1):
        for i in range(15):
            top = -99+i*5.3+rng.random()*3
            w = (i+2)**.94 * rng.uniform(.82,1.45)*side
            d = rng.uniform(4,9)+i*.64
            path.append(f'M0 {top:.1f}l{w:.1f} {d:.1f}l{-w*.42:.1f} -2l{w*.3:.1f} 4l{-w:.1f} -3Z')
    add(f'<path id="pine{variant}" d="{"".join(path)}"/>')
add('''</defs>
<rect width="1440" height="570" fill="url(#sky)"/>
<ellipse cx="700" cy="260" rx="730" ry="340" fill="url(#light)" opacity=".55"/>
<ellipse cx="295" cy="361" rx="310" ry="240" fill="url(#light)"/>
<circle cx="277" cy="352" r="59" fill="#fffce6"/>
<g fill="#fff" opacity=".63">
<path d="M0 128Q55 124 79 143Q122 137 151 156Q212 157 286 163H0ZM0 173L190 175L34 179H0Z"/>
<path d="M1440 99Q1404 98 1374 119Q1325 117 1300 135Q1245 132 1207 143L1098 150H1440ZM1440 156L1243 158L1340 161H1440Z"/>
<path d="M0 238Q76 216 101 242Q156 233 184 253L340 264H0ZM1440 215Q1417 210 1394 229Q1374 221 1348 237L1224 249H1440Z"/>
<path d="M82 301L229 293L318 299L407 308Z M1112 291L1308 273L1440 284V297Z"/>
</g>
<use href="#air" transform="translate(1255 212) scale(.95) rotate(6)"/>
<use href="#air" transform="translate(1339 255) scale(.37) rotate(-6)" opacity=".72"/>
<g fill="#43445c" opacity=".9">
<use href="#bird" transform="translate(159 217) scale(.82) rotate(12)"/>
<use href="#bird" transform="translate(203 201) scale(1) rotate(-6)"/>
<use href="#bird" transform="translate(238 226) scale(.64) rotate(21)"/>
<use href="#bird" transform="translate(110 241) scale(.48)"/>
<use href="#bird" transform="translate(1110 274) scale(.6) rotate(-10)"/>
<use href="#bird" transform="translate(1138 262) scale(.46) rotate(7)"/>
</g>''')

def y_at(points,x):
    for (a,b),(c,d) in zip(points,points[1:]):
        if a <= x <= c:
            return b+(d-b)*(x-a)/(c-a)
    return points[-1][1]


def ridge(points,color,rough=2,trees=0):
    start,end = points[0][0], points[-1][0]
    base = points[-1][1] if end < 1440 else points[0][1] if start > 0 else 575
    path = [f'M{start} {base}']
    for x in range(start,end+1,3):
        y = y_at(points,x)+rough*(sin(x*.12)*.4+sin(x*.038)*.5+rng.uniform(-.65,.65))
        path.append(f'L{x} {y:.0f}')
    path.append(f'L{end} {points[-1][1]}V{base}Z')
    add(f'<g fill="{color}"><path d="{"".join(path)}"/>')
    if trees:
        # irregular tree canopy, shrinking towards the lake
        x = start
        while x < end:
            h = trees*(.13+abs(x-720)/720)**2*rng.uniform(.25,1.05)
            y = y_at(points,x)+3
            add(f'<use href="#pine{rng.randrange(4)}" transform="translate({x} {y:.0f}) scale({h/90:.2f} {h/100:.2f})"/>')
            x += max(3,int(h*rng.uniform(.12,.26)))
    add('</g>')


ridge([(0,260),(160,351),(217,334),(270,366),(342,350),(378,372),(423,365),(555,411),(724,423),(901,397),(1033,347),(1094,369),(1160,321),(1212,354),(1318,282),(1440,307)],"#f6bb9b",5)
ridge([(0,291),(72,312),(115,300),(151,323),(196,338),(247,385),(303,373),(375,405),(466,396),(575,437),(724,456),(899,405),(969,410),(1081,372),(1125,386),(1260,314),(1285,335),(1370,305),(1440,276)],"#e49e8c",4)
add('''<path fill="#ffd5af" d="M0 291L71 312L115 300L151 323L195 338L247 386L180 352L147 349L170 346L119 319L99 326L111 309L72 322Z M1260 314L1212 362L1223 340L1163 379L1126 386L1186 352Z"/>
<rect y="315" width="1440" height="134" fill="url(#mist)"/>''')
ridge([(0,262),(35,281),(53,303),(117,335),(158,369),(201,373),(276,418),(314,405),(376,431),(432,424),(520,445),(643,462),(770,458),(892,430),(925,435),(1021,401),(1072,411),(1159,383),(1216,326),(1260,349),(1322,315),(1364,320),(1440,257)],"#b68588",4)
add('''<path d="M0 264L89 352L137 372L158 369L116 334L58 306L32 280ZM1216 326L1197 367L1179 369L1114 411L1159 382ZM1440 257L1407 314L1349 354L1361 321Z" fill="#ffc1a3" opacity=".78"/>
<rect y="335" width="1440" height="136" fill="url(#mist)"/>''')
ridge([(0,321),(96,367),(136,371),(184,395),(223,424),(342,451),(412,439),(510,468),(640,472),(732,469),(880,461),(969,432),(1006,443),(1083,421),(1170,414),(1290,355),(1358,359),(1440,323)],"#927889",2,10)
add('<rect y="379" width="1440" height="100" fill="url(#mist)" opacity=".7"/>')
add('<rect y="469" width="1440" height="101" fill="url(#lake)"/>')
for i in range(260):
    x = rng.randint(120,1320)
    y = rng.randint(470,570)
    add(f'<path stroke="{rng.choice(["#fff6db","#61799a","#fff6db"])}" opacity="{rng.uniform(.09,.6):.2f}" d="M{x} {y}h{rng.randint(3,80)}"/>')
ridge([(0,358),(103,385),(170,425),(221,432),(325,470),(460,477),(575,489),(624,492)],"#63657d",2,23)
ridge([(811,484),(910,478),(988,461),(1060,466),(1151,450),(1255,411),(1312,410),(1440,367)],"#64637d",2,23)
ridge([(0,417),(129,433),(221,473),(359,496),(454,505),(512,516)],"#424e67",2,51)
ridge([(960,516),(1074,496),(1155,487),(1232,457),(1286,452),(1440,392)],"#414e67",2,45)
add('''<path d="M513 516H299L453 524L380 526L491 533L0 548V510ZM960 516H1280V544L997 536L1136 527L976 522L1096 520Z" opacity=".25" fill="#414e67"/>
<g transform="translate(778 511)"><path d="M-12 0H12L8 4H-8Z" fill="#474c66"/><path d="M0-23V-2H-10Z M2-16L10-2H2Z" fill="#fff8df"/><path d="M-8 6H7L2 14Z" opacity=".5" fill="#ffe7cf"/></g>''')
ridge([(0,458),(75,481),(112,492),(202,503),(257,530),(340,542),(423,570)],"#25394f",3,90)
ridge([(1040,570),(1105,553),(1174,536),(1247,526),(1287,509),(1411,474),(1440,465)],"#24374e",3,85)
for x,h in [(10,255),(48,177),(103,147),(163,124),(207,80),(292,62),(1113,60),(1206,87),(1265,113),(1317,153),(1377,209),(1424,250)]:
    add(f'<use href="#pine{rng.randrange(4)}" fill="#1a2c41" transform="translate({x} 590) scale({h/100*1.13:.2f} {h/100:.2f})"/>')
add('</svg>')
(Path(__file__).resolve().parents[1]/'frontend/public/valley.svg').write_text('\n'.join(out))
