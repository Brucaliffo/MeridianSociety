# English lord c.1905, town dress: black frock coat, dove-grey waistcoat, grey striped trousers, grey silk tie,
# standing collar, black patent shoes, silk top hat.
import gent
OUTFIT = 'lord'
PIECES = ['shirt', 'trousers', 'waistcoat', 'coat', 'coatcollar', 'collar', 'tie', 'shoes', 'buttons', 'hat']
FABRICS = {0: 'wool', 1: 'stripe', 2: 'silk_grey', 3: 'cotton', 4: 'silk_grey', 5: 'horn', 6: 'leather', 7: 'rubber', 9: 'felt', 10: 'lining'}
RIGID = ('collar', 'tie', 'shoes', 'buttons', 'coatcollar', 'hat')
SKIRTS = ('coat',)


def build(body, log, only=()):
    gent.build_suit(OUTFIT, body, log, only, 'frock', {}, {}, 'top')
