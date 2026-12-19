# Marvelous Designer → MetaHuman: istruzioni

## 1. Importare il corpo (avatar)
I corpi sono in `avatars/`, già in posa A, in centimetri, rivolti verso +Z:

| File | Personaggio |
|---|---|
| `MH_arthur.obj` | Arthur (182 cm) |
| `MH_shapeB.obj` | donna media: cameriera |
| `MH_shapeE.obj` | donna più robusta |
| `MH_shapeA.obj`, `MH_shapeD.obj` | altre donne |
| `MH_shapeC.obj`, `MH_shapeF.obj` | altri uomini |

In Marvelous: **File → Importa → OBJ** (oppure trascina il file nella finestra).
- Tipo di caricamento: **Apri come avatar** (non come indumento).
- Scala: **cm**.
- Non spostare né ruotare l'avatar: il vestito deve tornare esattamente sul corpo.

## 2. Fare il vestito
- Disegna i cartamodelli nella finestra 2D, cucili e simula (barra spaziatrice).
- **Un tessuto (Fabric) per ogni capo**, e dagli un nome parlante con il materiale dentro, ad esempio:
  `Camicia_Cotone`, `Gonna_Lana`, `Grembiule_Lino`, `Panciotto_Seta`, `Giacca_Lana`, `Fodera_Seta`.
  - Il nome diventa il pezzo in Unreal.
  - La parola del materiale (cotone/lana/lino/seta/pelle/feltro/velluto/tweed, anche in inglese) decide spessore e resa.
  - Gonne, cappotti, code del frac e grembiuli vengono riconosciuti dal nome (gonna, cappotto, frac, grembiule, abito...) e seguono le gambe in modo morbido.
- Particle Distance (finezza della maglia): circa **10–12 mm** per la prova, **6–8 mm** per il definitivo.

## 3. Esportare
**File → Esporta → OBJ (Selezionati)**, solo gli indumenti, senza avatar:
- Scala **cm**;
- **Thin** (spessore singolo: lo spessore lo aggiungo io);
- **Unified UV** attivo;
- **Weld** attivo;
- un solo file per il vestito intero.

Salvalo in `garments/` con un nome semplice, ad esempio `cameriera_shapeB.obj`. Poi dimmi solo il nome del file.

## 4. Cosa faccio io dopo
```
md_import.py <nome> <corpo> garments/<file>.obj    → pezzi
finish.py <nome> <corpo>                          → spessore, pesi gonne, anteprima
ue_outfit.py                                      → Skeletal Mesh + Chaos Cloth + Outfit ridimensionabile
```
Poi lo provo in gioco e lo adatto a tutti gli altri corpi con il ridimensionatore Epic (come la camicetta Altena).

## Consigli
- Va bene partire dagli **esempi di Marvelous** (camicie, gonne, giacche) e modificarli: è il modo più veloce di imparare.
- Le texture (trama, cuciture, bottoni) le facciamo dopo. Intanto conta la forma.
