"""Read official SVG path syntax as geometry, without executing source JavaScript."""
import math
import re

_TOKEN=re.compile(r'[MmLlHhVvCcSsQqTtZz]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?')


def path_polylines(path,tolerance=.001):
    """Resolve implicit repeats/relative commands and adaptively flatten curves.

    Return separate subpaths so unrelated move commands are never connected.
    Unsupported commands fail closed; callers retain generic geometry.
    """
    if re.sub(_TOKEN,'',path).strip(' ,\r\n\t'):raise ValueError('Unsupported SVG command or token')
    tokens=_TOKEN.findall(path);index=0;command=None;current=(0.,0.);start=current;previous='';control=None;lines=[];points=[]
    def number():
        nonlocal index
        if index>=len(tokens) or tokens[index].isalpha():raise ValueError('Incomplete SVG arguments')
        result=float(tokens[index]);index+=1
        if not math.isfinite(result):raise ValueError('Non-finite SVG coordinate')
        return result
    def point(relative):
        x,y=number(),number();return (x+current[0],y+current[1]) if relative else (x,y)
    def flatten(p0,p1,p2,p3,depth=0):
        # Flatness measured against the entire control polygon, not just midpoint.
        dx,dy=p3[0]-p0[0],p3[1]-p0[1];length=math.hypot(dx,dy)
        def distance(p):
            if not length:return math.dist(p0,p)
            fraction=max(0.,min(1.,((p[0]-p0[0])*dx+(p[1]-p0[1])*dy)/(length*length)))
            return math.dist(p,(p0[0]+fraction*dx,p0[1]+fraction*dy))
        if max(distance(p1),distance(p2))<=tolerance:
            points.append(p3);return
        if depth>=20:raise ValueError('SVG curve exceeds flattening budget')
        mid=lambda a,b:((a[0]+b[0])/2,(a[1]+b[1])/2)
        a,b,c=mid(p0,p1),mid(p1,p2),mid(p2,p3);d,e=mid(a,b),mid(b,c);f=mid(d,e)
        flatten(p0,a,d,f,depth+1);flatten(f,e,c,p3,depth+1)
    while index<len(tokens):
        if tokens[index].isalpha():command=tokens[index];index+=1
        if command is None:raise ValueError('SVG path has no command')
        upper=command.upper();relative=command.islower();old=current
        if upper=='Z':
            if not points:raise ValueError('SVG close without path')
            if points[-1]!=start:points.append(start)
            current=start;control=None;previous=upper;command=None;continue
        if upper=='M':
            current=point(relative)
            if points:lines.append(points)
            points=[current];start=current;command='l' if relative else 'L'
        elif upper=='L':current=point(relative);points.append(current)
        elif upper=='H':current=(number()+(current[0] if relative else 0),current[1]);points.append(current)
        elif upper=='V':current=(current[0],number()+(current[1] if relative else 0));points.append(current)
        elif upper in ['C','S']:
            p1=point(relative) if upper=='C' else (2*current[0]-control[0],2*current[1]-control[1]) if previous in ['C','S'] and control else current
            p2=point(relative);current_end=point(relative);flatten(old,p1,p2,current_end);current=current_end;control=p2
        elif upper in ['Q','T']:
            p1=point(relative) if upper=='Q' else (2*current[0]-control[0],2*current[1]-control[1]) if previous in ['Q','T'] and control else current
            current_end=point(relative);c1=(old[0]+2*(p1[0]-old[0])/3,old[1]+2*(p1[1]-old[1])/3);c2=(current_end[0]+2*(p1[0]-current_end[0])/3,current_end[1]+2*(p1[1]-current_end[1])/3)
            flatten(old,c1,c2,current_end);current=current_end;control=p1
        else:raise ValueError('Unsupported SVG command')
        if upper not in ['C','S','Q','T']:control=None
        previous=upper
        if sum(map(len,lines))+len(points)>20000:raise ValueError('SVG path exceeds point budget')
    if points:lines.append(points)
    return lines


def source_feet_path(path,has_transform=False):
    """Use the explicit aZ() transform in the archived official player asset.

    This converts stadium artwork, not raw hc hit coordinates. Never fit this
    transform against dimensions or player points.
    """
    output=[]
    for line in path_polylines(path):
        coords=[]
        for x,y in line:
            if has_transform:x,y=.98*x+250,-.98*y+420
            coords.append(((x-125)*2.42,(y-202)*-2.42))
        output.append('M'+'L'.join(f'{x:.6f} {y:.6f}' for x,y in coords))
        # SVG fill implicitly closes open subpaths; preserve that boundary.
        output.append('Z')
    return ''.join(output)


def ray_anchors(path):
    lines=path_polylines(path);cross=lambda a,b:a[0]*b[1]-a[1]*b[0];result={}
    for key,angle in [('lf_line',-45),('cf',0),('rf_line',45)]:
        ray=math.sin(math.radians(angle)),math.cos(math.radians(angle));hits=[]
        for line in lines:
            closed=line if not line or line[0]==line[-1] else [*line,line[0]]
            for p,q in zip(closed,closed[1:]):
                segment=q[0]-p[0],q[1]-p[1];denominator=cross(ray,segment)
                if abs(denominator)<1e-9:continue
                radius,fraction=cross(p,segment)/denominator,cross(p,ray)/denominator
                if radius>0 and -1e-8<=fraction<=1+1e-8:hits.append(radius)
        result[key]=max(hits) if hits else None
    return result
