"""Build Smart Power public files and authenticated Netlify Function templates."""
from pathlib import Path
import importlib.util
import json
import re
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / 'i/outputs/smart-power-dashboard'
DESTINATION = REPO / 'dist/site'


def add_site_credit(html):
    start = html.find('<footer')
    end = html.find('</footer>', start) if start >= 0 else -1
    if start < 0 or end < 0:
        return html

    footer = html[start:end + len('</footer>')]
    copyright = re.search(r'<small\b[^>]*>\s*©.*?</small>', footer, flags=re.DOTALL)
    tagline = re.search(r'<p\b[^>]*>\s*Built with clarity\. Delivered with care\.\s*</p>', footer, flags=re.DOTALL)
    admin = re.search(r'<a\s+class="portal-btn".*?</a>', footer, flags=re.DOTALL)

    if not (copyright and tagline):
        return html

    admin_link = admin.group(0) if admin else ''
    updated_footer = (
        '<footer class="site-footer">'
        '<div class="site-footer-left">'
        + copyright.group(0)
        + admin_link
        + '</div>'
        + '<p class="footer-tagline">Built with clarity. Delivered with care.</p>'
        + '<p class="site-credit">Website edited by: '
        + '<a href="https://anzar-afeek-portfolio.netlify.app/" target="_blank" rel="noopener noreferrer">'
        + '<strong>Afeek_0x1337 Technology</strong></a></p>'
        + '</footer>'
    )
    return html[:start] + updated_footer + html[end + len('</footer>'):]


def build(destination=DESTINATION):
    spec=importlib.util.spec_from_file_location('smart_power_source',SOURCE/'server.py')
    app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)
    destination=Path(destination)
    if destination.exists():shutil.rmtree(destination)
    destination.mkdir(parents=True)
    public={name for name in app.PUBLIC_FILES if name.endswith('.html')}|{'public.css','public.js','i18n.js','assets/smart-power-logo.png'}
    site_photos={"beautiful-view-construction-site-city-sunset.jpg","carpenter-drawing-plans-with-tools.jpg","carpenter-male-dressed-safety-yellow-cap-works-with-chain-saw-garage.jpg","construction-high-rise-building-sunset.jpg","construction-plans-with-yellow-helmet-drawing-tools-bluep.jpg","construction-site-with-cranes-cityscape-background.jpg","construction-worker-engineer-working-together-construction-site.jpg","construction-workers-welding-steel-beams.jpg","engineering-objects-workplace-top-view-construction-concept-engineering-tools-vintage-tone-retro-filter-effect-soft-focus-selective-focus.jpg","large-building-site.jpg","male-electrician-working-electrical-panel-male-electrician-overalls.jpg","man-electrical-technician-working-switchboard-with-fuses.jpg","man-installs-heating-system-house-checks-pipes-with-wrench.jpg","scene-construction-site-with-equipment.jpg","happy-male-engineer-with-safety-helmet-smiling-while-cutting-wooden-panel-with-electric-machine.jpg"}
    public |= {f'assets/{photo}' for photo in site_photos if (SOURCE/'assets'/photo).is_file()}
    assets={'app.js','app.css','auth.css','profile.js','staff.js'}
    config='<link rel="icon" type="image/png" href="/assets/smart-power-logo.png"><script src="/hosting-config.js"></script><style>footer.site-footer{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1fr);align-items:center;gap:.5rem;padding:.4rem 2.5vw}footer.site-footer .site-footer-left{justify-self:start;display:flex;align-items:center;gap:.7rem;flex-wrap:wrap}footer.site-footer .site-footer-left>small{margin:0;color:#7896a8;font-size:.62rem;line-height:1.3}footer.site-footer .site-footer-left .portal-btn{align-self:center;padding:.3rem .48rem;font-size:.55rem;border-radius:4px}footer.site-footer .footer-tagline{justify-self:center;text-align:center;margin:0;color:#7896a8;font-size:.62rem;line-height:1.3}footer.site-footer .site-credit{justify-self:end;text-align:right;margin:0;color:#7896a8;font-size:.6rem;line-height:1.35}footer.site-footer .site-credit a{color:#d7eaf4;text-decoration:underline;text-underline-offset:2px}footer.site-footer .site-credit a:hover{color:#78bee9}@media(max-width:760px){footer.site-footer{grid-template-columns:1fr;gap:.4rem;padding:.45rem 5vw}footer.site-footer .site-footer-left{gap:.5rem}footer.site-footer .footer-tagline{justify-self:start;text-align:left}footer.site-footer .site-credit{justify-self:start;text-align:left}}</style>'
    for name in sorted(public|assets):
        target=destination/name;target.parent.mkdir(parents=True,exist_ok=True)
        if name.endswith('.html'):
            content=add_site_credit((SOURCE/name).read_text())
            target.write_text(content.replace('</head>',config+'</head>'))
        else:shutil.copyfile(SOURCE/name,target)
    founder_photo=REPO/'CEO .png'
    if not founder_photo.is_file():
        raise FileNotFoundError('CEO .png was not found in the repository root')
    founder_photo_target=destination/'assets'/'CEO.png'
    founder_photo_target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(founder_photo,founder_photo_target)
    (destination/'hosting-config.js').write_text('window.SMART_POWER_HOSTING = {"formMode":"backend","database":true};\n')
    templates={}
    for name in app.ADMIN_PAGES|set(app.ROLE_PAGES):
        templates[name]=add_site_credit((SOURCE/name).read_text()).replace('</head>',config+'</head>')
    (REPO/'netlify/lib/templates.mjs').write_text('export default '+json.dumps(templates,ensure_ascii=False)+';\n')
    subprocess.run([sys.executable,str(REPO/'scripts/generate_manifest.py')],check=True)
    redirects=[]
    for prefix in ['auth','api','admin']:
        redirects.append(f'/{prefix}/* /.netlify/functions/company/{prefix}/:splat 200!')
    for name in sorted(templates):redirects.append(f'/{name} /.netlify/functions/company/{name} 200!')
    for name in app.DISABLED_PAGES:redirects.append(f'/{name} /404.html 404!')
    redirects+=['/smart_power.db /404.html 404!','/server.py /404.html 404!','/tests/* /404.html 404!']
    (destination/'_redirects').write_text('\n'.join(redirects)+'\n')
    (destination/'404.html').write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/public.css"><link rel="icon" type="image/png" href="/assets/smart-power-logo.png"><title>Page not found | Smart Power</title></head><body><main class="page-intro"><h1>Page not found</h1><a class="button solid" href="/">Back to website</a></main></body></html>')
    assert not any((destination/name).exists() for name in templates)
    assert not any(p.suffix in {'.db','.py','.pyc'} for p in destination.rglob('*') if p.is_file())
    print(f'Full Netlify build ready: {len(public)} public assets, {len(templates)} authenticated pages, external Postgres + private Blobs.')
    return destination

if __name__=='__main__':build()
