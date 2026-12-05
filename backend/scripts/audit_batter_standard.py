"""Compare archived Savant Standard table with the official MLB snapshot."""
from html.parser import HTMLParser
from hashlib import sha256
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.config import settings
from app.services.batter_standard_service import get_batter_standard

class Table(HTMLParser):
    def __init__(self):super().__init__();self.rows=[];self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.row=[]
        elif tag in ['td','th']:self.cell=[]
    def handle_data(self,data):
        if self.cell is not None:self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ['td','th'] and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()));self.cell=None
        elif tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None

def main():
    path=settings.data_dir/'research/batter_standard_probe/savant_career.json'
    raw=path.read_bytes();body=json.loads(raw);parser=Table();parser.feed(body['hittingTable'])
    headers=parser.rows[0];rows=[dict(zip(headers,row)) for row in parser.rows[1:] if len(row)==len(headers)]
    data=get_batter_standard(680779,2026)
    keys=['G','PA','AB','R','H','2B','3B','HR','RBI','BB','SO','SB','CS','HBP','AVG','OBP','SLG','OPS']
    matched=0
    for row in data['rows']:
        official=next(r for r in rows if r.get('Season','').replace('*','')==str(row['year']))
        for key in keys:
            actual=str(row[key]).removeprefix('0.') if key in ['AVG','OBP','SLG','OPS'] else str(row[key])
            expected=official[key].removeprefix('.') if key in ['AVG','OBP','SLG','OPS'] else official[key].replace(',','')
            assert actual.removeprefix('.')==expected,(row['year'],key,actual,expected)
            matched+=1
    # The career AJAX endpoint omits its footer; the archived official player
    # page contains the Standard footer with the same column contract.
    page_path=settings.data_dir/'research/ballpark_sources/player.html'
    page=page_path.read_text(encoding='utf-8');start=page.index('<table',page.index('id="hittingStandard"'))
    stop=page.index('</table>',start)+len('</table>');full=Table();full.feed(page[start:stop])
    full_rows=[dict(zip(full.rows[0],row)) for row in full.rows[1:]]
    career=next(r for r in full_rows if 'Seasons' in r.get('Season',''))
    for key in keys:
        actual=str(data['total'][key]).lstrip('0') if key in ['AVG','OBP','SLG','OPS'] else str(data['total'][key])
        expected=career[key].replace(',','')
        assert actual==expected,('career',key,actual,expected)
        matched+=1
    root=settings.data_dir/'Batter/standard';pointer=json.loads((root/'current.json').read_text())
    index=json.loads((root/pointer['snapshot_path']).read_text(encoding='utf-8'))
    report=dict(schema='batter_standard_audit_v1',player_id=680779,year=2026,players_collected=len(index['players']),
                source='MLB StatsAPI yearByYear/career, gameType=R, sportId=1',source_version=pointer['version'],
                savant_reference='https://baseballsavant.mlb.com/player-services/stats?statType=career&leagueType=mlb&playerId=680779&gameType=R',
                savant_raw_sha256=sha256(raw).hexdigest(),savant_player_page_sha256=sha256(page_path.read_bytes()).hexdigest(),matched_values=matched,years=len(data['rows']),
                status='passed_source_comparison',ui_acceptance='pending')
    output=settings.data_dir/'sample/petehub_batter_overview_standard_v1.json';output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
