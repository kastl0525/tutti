// Begriffe je Art der Sammlung (docs/wording.md): Marschbuch mit Märschen, Konzertmappe mit Stücken.
import type { BookKind } from './api';

export interface Terms {
  kind: BookKind;
  book: string;
  books: string;
  /** Akkusativ/Dativ-Formen, wo sie sich unterscheiden */
  aBook: string; // „ein Marschbuch“ / „eine Konzertmappe“
  theBook: string; // „das Marschbuch“ / „die Konzertmappe“
  thisBook: string; // „dieses Marschbuch“ / „diese Konzertmappe“
  newBook: string; // „Neues Marschbuch“ / „Neue Konzertmappe“
  ofNewBook: string; // „des neuen Marschbuchs“ / „der neuen Konzertmappe“
  ofBook: string; // „des Marschbuchs“ / „der Konzertmappe“
  piece: string;
  pieces: string;
  newPiece: string; // „Neuer Marsch“ / „Neues Stück“
  ofNewPiece: string; // „des neuen Marsches“ / „des neuen Stücks“
  noPiece: string; // „Kein Marsch“ / „Kein Stück“
  aPiece: string; // Akkusativ: „einen Marsch“ / „ein Stück“
  inThisPiece: string; // „in diesem Marsch“ / „in diesem Stück“
  firstPiece: string; // „den ersten Marsch“ / „das erste Stück“
  path: string; // Listen-Route
  device: string; // wo es gelesen wird
}

export const TERMS: Record<BookKind, Terms> = {
  marsch: {
    kind: 'marsch',
    book: 'Marschbuch',
    books: 'Marschbücher',
    aBook: 'ein Marschbuch',
    theBook: 'das Marschbuch',
    thisBook: 'dieses Marschbuch',
    newBook: 'Neues Marschbuch',
    ofNewBook: 'des neuen Marschbuchs',
    ofBook: 'des Marschbuchs',
    piece: 'Marsch',
    pieces: 'Märsche',
    newPiece: 'Neuer Marsch',
    ofNewPiece: 'des neuen Marsches',
    noPiece: 'Kein Marsch',
    aPiece: 'einen Marsch',
    inThisPiece: 'in diesem Marsch',
    firstPiece: 'den ersten Marsch',
    path: '#/buecher',
    device: 'PocketBook und Tablet',
  },
  konzert: {
    kind: 'konzert',
    book: 'Konzertmappe',
    books: 'Konzertmappen',
    aBook: 'eine Konzertmappe',
    theBook: 'die Konzertmappe',
    thisBook: 'diese Konzertmappe',
    newBook: 'Neue Konzertmappe',
    ofNewBook: 'der neuen Konzertmappe',
    ofBook: 'der Konzertmappe',
    piece: 'Stück',
    pieces: 'Stücke',
    newPiece: 'Neues Stück',
    ofNewPiece: 'des neuen Stücks',
    noPiece: 'Kein Stück',
    aPiece: 'ein Stück',
    inThisPiece: 'in diesem Stück',
    firstPiece: 'das erste Stück',
    path: '#/konzertmappen',
    device: 'Tablet',
  },
};

export const termsFor = (kind: BookKind | undefined): Terms => TERMS[kind ?? 'marsch'];

export const pieceCount = (n: number, t: Terms) => `${n} ${n === 1 ? t.piece : t.pieces}`;
