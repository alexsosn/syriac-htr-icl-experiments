import unicodedata as U
LETTERS='ܐܒܓܕܗܘܙܚܛܝܟܠܡܢܣܥܦܨܩܪܫܬ'
def normalize(s,mode='full'):
 s=U.normalize('NFC',s.replace('\u0724','\u0723'))
 if mode in ('no_marks','letters'): s=''.join(c for c in s if not U.category(c).startswith('M'))
 if mode=='letters': s=''.join(c for c in s if not U.category(c).startswith('P') and c!='\u070f')
 return ' '.join(s.split())
def base(s): return ' '.join(''.join(c for c in normalize(s) if c in LETTERS or c==' ').split())
if __name__=='__main__':
 for mode in ('full','no_marks','letters'):
  assert normalize('ܤܛܢܐ',mode)=='ܣܛܢܐ'
  assert normalize(normalize(' ܤܛܢܐ̈. ',mode),mode)==normalize(' ܤܛܢܐ̈. ',mode)
