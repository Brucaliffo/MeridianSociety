# Scotland Yard inspector c.1905: grey worsted lounge suit (jacket, waistcoat, trousers), white shirt and collar,
# dark tie, black boots, bowler hat.
import gent
OUTFIT = 'commissario'
PIECES = ['shirt', 'trousers', 'waistcoat', 'coat', 'coatcollar', 'collar', 'tie', 'shoes', 'buttons', 'hat']
FABRICS = {0: 'worsted_grey', 1: 'worsted_grey', 2: 'serge', 3: 'cotton', 4: 'silk', 5: 'horn', 6: 'leather', 7: 'rubber', 9: 'felt', 10: 'lining'}
RIGID = ('collar', 'tie', 'shoes', 'buttons', 'coatcollar', 'hat')


def build(body, log, only=()):
    gent.build_suit(OUTFIT, body, log, only, 'lounge', {}, {}, 'bowler', boots=9.0)
