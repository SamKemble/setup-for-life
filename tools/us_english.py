"""US English pass for visible copy. Run: python3 tools/us_english.py [files...]
Safe to run again: each swap only matches the UK wording."""
import re, sys, glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SWAPS = [  # (pattern, replacement); plain text unless it starts with re:
    ('re:\\bMum\\b', 'Mom'),
    ('Pocket money', 'Spending money'), ('pocket money', 'spending money'),
    ('Savings pot', 'Savings bucket'), ('savings pot', 'savings bucket'), ('job pot', 'job bucket'),
    ('Parent sets up the pot', 'Parent sets up the bucket'), ('>Create pot<', '>Create bucket<'),
    ('New pot for Maya', 'New bucket for Maya'), ('Hidden pot reveal', 'Hidden bucket reveal'),
    ('Football club and boots', 'Soccer club and cleats'), ('Football boots', 'Soccer cleats'),
    ('re:/basket\\|football/i', '/basket|football|soccer/i'), ('re:/basket\\|football\\|soccer\\|soccer/i', '/basket|football|soccer/i'),
    ('re:(["\'>])Football(["\'<])', '\\1Soccer\\2'), ('name: "Boots"', 'name: "Cleats"'),
    ('ICN.Football', 'ICN.Soccer'), ('Summer holiday', 'Summer vacation'), ('Current account', 'Checking account'),
    ('$65 board,', '$65 rent,'), ('savings, board and your college fund', 'savings, rent and your college fund'),
    ('board always takes 10%', 'rent always takes 10%'), ('Board comes off first, then your savings.', 'Rent comes off first, then your savings.'),
    ('What changes when board stops and rent starts.', 'What changes when you move out and rent a place.'),
    ('n: "Board"', 'n: "Rent"'), ('re:>Board<', '>Rent<'), ('Fixed while you live at home', 'To Mom and Dad while you live at home'),
    ('A lift home', 'A ride home'),
    ('Sweets cost $3, so he did a poo.', 'Candy cost $3, so he did a poop.'), ("'Sweets'", "'Candy'"), ('re:>Sweets<', '>Candy<'),
    ('Help with the garden', 'Help with the yard'),
    ('Talk at the till, not at the table', 'Talk at the checkout, not at the table'), ('at the till', 'at the checkout'),
    ('3 of 4 subjects', '3 of 4 classes'), ('week 15 of term', 'week 15 of semester'), ('this term', 'this semester'),
    ('Term abroad', 'Semester abroad'), ('Shared flat', 'Shared apartment'), ('colour stripe', 'color stripe'),
    ('Tidy your room', 'Clean your room'), ('Tidied his room', 'Cleaned his room'), ('tidied his room', 'cleaned his room'),
    ('Room tidy', 'Clean room'),
]
def run(path):
    s = open(path).read(); n0 = s
    for a, b in SWAPS:
        s = re.sub(a[3:], b, s) if a.startswith('re:') else s.replace(a, b)
    if s != n0: open(path, 'w').write(s); return True
    return False
if __name__ == '__main__':
    files = sys.argv[1:] or [ROOT + f for f in ['index.html', 'leo/index.html', 'maya/index.html', 'parent/index.html', 'parent/kids/index.html', 'parent/plan/index.html', 'parent/hub/index.html']] + sorted(glob.glob(ROOT + 'flows/boards/*.html')) + [ROOT + 'flows/index.html']
    for f in files:
        if run(f): print('changed', f.replace(ROOT, ''))
