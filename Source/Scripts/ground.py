"""Original Yoshinobu-inspired ML5 parts in the H3 game's metre scale."""

from math import cos, pi, sin, sqrt

from assets import Model, box, capped, skin, transform, tube


PAD_TOWER_X = 4.65
PAD_DECK = -.35
PAD_OPEN = 3.60
LOW_HOSE = 23.35
HIGH_HOSE = 27.45
HOSE_X = -1.02
LIGHTNING_SOCKETS = ((-5.8, -6.45), (-5.8, 6.45))


def bar(model, start, end, size, material="alloy", parent=None):
    model.add(material, tube([start,end],size,4),parent)


def railing(model, start, end, z):
    x,y=start
    u,v=end
    for level in (.37,.66):
        model.add("alloy",tube([(x,y,z+level),(u,v,z+level)],.025,6))
    length=sqrt((u-x)**2+(v-y)**2)
    count=max(1,int(length/.82))
    for n in range(count+1):
        f=n/count
        a,b=x+(u-x)*f,y+(v-y)*f
        model.add("alloy",tube([(a,b,z),(a,b,z+.69)],.027,6))


def lattice(model, z0, z1, widths, cx=0, cy=0, alternating=False):
    for section,(r0,r1) in enumerate(zip(widths,widths[1:])):
        b=z0+(z1-z0)*section/(len(widths)-1)
        t=z0+(z1-z0)*(section+1)/(len(widths)-1)
        material=("beaconRed" if section%4 in (0,1) else "white") if alternating else "alloy"
        for i,(x,y) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
            u,v=((1,-1),(1,1),(-1,1),(-1,-1))[i]
            lo=(cx+x*r0,cy+y*r0,b)
            hi=(cx+x*r1,cy+y*r1,t)
            nlo=(cx+u*r0,cy+v*r0,b)
            nhi=(cx+u*r1,cy+v*r1,t)
            bar(model,lo,hi,.065,material)
            bar(model,lo,nlo,.046,material)
            bar(model,lo,nhi,.035,material)
            bar(model,hi,nlo,.035,material)


def platform():
    m=Model("ml5")
    pivot=transform("ml5Pivot",(0,0,-1.23))
    stretch=transform("ml5Stretch")
    anchor=transform("ml5Anchor",(0,0,-3.39))
    animation=transform("ml5Animation")
    m.root.children.extend((pivot,stretch,anchor,animation))
    for direction in (-1,1):
        for center, size in (
            ((direction*5.00,0,-.63),(2.8,14.95,.58)),
            ((0,direction*5.49,-.63),(7.20,3.78,.58)),
        ):
            m.add("white",box(center,size))
            m.collider(box(center,size),name=f"deck{direction:+d}_{size[0]}")
        m.add("jacket",box((direction*5.15,0,-1.21),(2.39,14.62,.105)))
        m.add("padBlue",box((direction*6.37,0,-1.65),(.20,14.34,1.15)))
        for y in (-6.6,-4.5,-2.5,2.5,4.5,6.6):
            feet=(direction*5.78,y,-3.34)
            top=(direction*5.78,y,-.92)
            bar(m,feet,top,.18,"padBlue",stretch)
            bar(m,feet,(direction*4.06,y+.40,-1.01),.11,"padBlue",stretch)
            m.add("concrete",box((direction*5.78,y,.012),(.85,.89,.16)),anchor)
        for x in (-5.42,5.42):
            bar(m,(x,direction*7.0,-2.88),(x*.73,direction*7.0,-1.08),.12,"alloy")
        railing(m,(direction*6.36,-7.37),(direction*6.36,7.37),PAD_DECK)
        railing(m,(-6.35,direction*7.37),(6.35,direction*7.37),PAD_DECK)
    for mode, skew in (("",0),("Two",pi/4)):
        layout=transform("ml5Layout"+(mode or "Standard"))
        animation.children.append(layout)
        for k in range(4):
            a=k*pi/2+skew
            c,s=cos(a),sin(a)
            hinge=3.61/max(abs(c),abs(s))
            arm=hinge-1.75
            body=transform(f"ml5Jaw{mode}{k}",(hinge*c,hinge*s,-.30),(cos(a/2),0,0,sin(a/2)))
            layout.children.append(body)
            m.add("dark",box((-.23,0,-.08),(.65,.55,.42)),body)
            m.add("alloy",box((-arm/2,0,-.06),(arm,.30,.23)),body)
            m.add("jacket",box((-arm,0,.25),(.40,.49,.57)),body)
            bar(m,(-.10,.14,-.33),(-arm+.31,.14,-.13),.078,"titanium",body)
    m.add("ml5mark",box((-6.404,2.4,-.78),(.026,1.98,.54)))
    m.save()


def service_tower(branded=True):
    m=Model("mast" if branded else "mastBare")
    m.add("white",skin([(0,0),(0,1.10),(.62,1.10),(6.6,.88),(15,.82),(20.8,.80)],56))
    m.add("alloy",box((.14,0,.20),(2.40,2.91,.40)))
    m.add("white",box((.46,0,9.43),(1.13,1.77,17.92)))
    m.add("padBlue",box((.46,0,8.35),(1.16,1.80,1.44)))
    m.add("padBlue",skin([(7.63,1.052),(9.08,1.042)],56))
    m.add("white",skin([(18,.73),(25.8,.73),(26.42,.61),(27.08,.61)],56,center=(0,.48)))
    m.add("white",skin([(10.4,.51),(29.15,.51),(29.52,.40)],48,center=(1.08,-.43)))
    for z in (2.12,8.93,15.2,20.18,23.35,27.45):
        m.add("alloy",box((-.55,.03,z-.095),(2.13,2.24,.19)))
        railing(m,(-1.56,-1.05),(-1.56,1.05),z)
        railing(m,(-1.56,1.05),(.48,1.05),z)
        bar(m,(-1.50,.85,z-.09),(-.32,.81,z-1.09),.056,"jacket")
        bar(m,(-1.48,-.85,z-.09),(-.32,-.81,z-1.09),.056,"jacket")
    for x in (.12,.44):
        m.add("jacket",tube([(x,-.90,1),(x,-.91,22.50)],.076,9))
    for y in (.63,.94):
        m.add("alloy",tube([(-.94,y,1.62),(-.94,y,27.2)],.025,6))
    for n in range(71):
        z=1.62+n*.36
        m.add("alloy",tube([(-.944,.63,z),(-.944,.94,z)],.021,5))
    lattice(m,26.83,33.8,[.44,.45,.43,.40,.32,.30,.23],cy=.48)
    lattice(m,29.3,36.4,[.38,.36,.33,.31,.25,.20,.14],cx=1.08,cy=-.43)
    m.add("titanium",tube([(1.08,-.43,36.37),(1.08,-.43,38.2)],.042,8))
    m.add("titanium",tube([(0,.48,33.8),(0,.48,35.35)],.047,8))
    if branded:
        m.add("ml5mark",box((-.915,0,3.06),(.02,1.04,.71)))
    m.collider(box((.24,0,8.5),(1.48,1.69,16.9)),name="lowerMast")
    m.collider(box((.47,.10,24.3),(1.05,1.23,14.4)),name="upperMast")
    m.save()


def umbilical(name, reach, sag, radius):
    m=Model(name)
    m.add("dark",box((.07,0,.05),(.31,.43,.35)))
    m.add("jacket",box((.034,0,-.22),(.27,.29,.21)))
    hub=transform("h3Hose")
    m.root.children.append(hub)
    pts=[(-reach*u/24,0,-4*sag*(u/24)*(1-u/24)) for u in range(25)]
    m.add("umbilical",tube(pts,radius,10),hub)
    tip=transform("h3Plug",(-reach,0,0))
    m.root.children.append(tip)
    m.add("alloy",box((-.04,0,0),(.30,.29,.25)),tip)
    m.add("jacket",box((-.19,0,0),(.12,.25,.21)),tip)
    m.collider(box((.081,0,.047),(.16,.33,.24)),name="mountOnly")
    m.save()


def lightning():
    m=Model("lightning")
    m.add("concrete",box((0,0,-.16),(2.45,2.45,.32)))
    for x in (-.87,.87):
        for y in (-.87,.87):
            m.add("alloy",box((x,y,.04),(.38,.38,.28)))
    lattice(m,.14,27.7,[1.02,.93,.84,.76,.70,.61,.54,.49,.43,.39,.33,.31,.29],alternating=True)
    m.add("titanium",tube([(0,0,27.66),(0,0,30.50)],.036,8))
    for a in range(4):
        angle=a*pi/2
        bar(m,(.27*cos(angle),.27*sin(angle),27.45),(0,0,28.35),.026,"titanium")
    m.collider(box((0,0,-.16),(2.35,2.35,.31)))
    m.save()


def service_yard():
    m=Model("serviceYard")
    m.add("concrete",box((0,0,-.24),(4.55,3.82,.48)))
    m.add("white",box((-1.31,-.42,.59),(1.40,2.39,1.10)))
    m.add("padBlue",box((-1.31,-.42,1.17),(1.55,2.52,.12)))
    m.add("alloy",box((-1.31,-1.63,.47),(.92,.10,.95)))
    for x,y,r,h in ((.67,.66,.68,1.54),(1.16,-.72,.48,1.71)):
        m.add("white",skin([(.18,0),(.21,r*.56),(.34,r),(.34+h,r),(.58+h,r*.82),
                            (.69+h,0)],40,center=(x,y)))
        m.add("jacket",tube([(x,y,h+.48),(x,y+.57,h+.48),(x,y+.57,.16),(-1.25,y+.57,.16)],.073,8))
    for x in (-2.03,1.94):
        bar(m,(x,1.57,0),(x,1.57,1.91),.046,"alloy")
        m.add("cream",box((x,1.47,1.89),(.19,.28,.14)))
    railing(m,(-2.20,1.63),(2.20,1.63),0)
    m.collider(box((0,0,-.24),(4.52,3.80,.46)))
    m.save()


def trench():
    m=Model("trench")
    # Open between the two outboard walls and through both ends of the launch deck.
    for side in (-1,1):
        m.add("concrete",box((side*4.44,0,-.96),(1.36,12.88,1.92)))
        m.add("dark",box((side*3.79,0,-.96),(.10,12.92,1.79)))
        m.collider(box((side*4.44,0,-.96),(1.33,12.86,1.90)),name=f"trenchWall{side:+d}")
        for i in range(-4,5):
            m.add("alloy",box((side*3.72,i*1.35,-.19),(.17,.14,.12)))
    m.save()


def make_ground_assets():
    platform()
    service_tower()
    service_tower(branded=False)
    umbilical("hoseUpper",2.06,1.28,.074)
    umbilical("hoseLower",2.06,1.02,.091)
    lightning()
    service_yard()
    trench()
