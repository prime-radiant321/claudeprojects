"""One clock for picture, words and sound. Scene lengths are whole seconds: one second = one block."""
SCENES = [('s1', 16), ('s2', 10), ('s3', 12), ('s4', 15), ('s5', 17), ('s6', 11), ('s7', 9), ('title', 3), ('s8', 20)]
START, _t = {}, 0
for _n, _d in SCENES:
    START[_n] = _t; _t += _d
TOTAL = _t
# (scene, from, to, text, style)
WORDS = [
 ('s1', 1.4, 4.9, 'At the bottom of the Pacific\nlies a piece of money.', 'left'),
 ('s1', 5.4, 8.2, 'It sank in a storm,\ngenerations ago.', 'left'),
 ('s1', 8.7, 11.2, 'Nobody has touched it since.', 'left'),
 ('s1', 11.8, 15.3, 'And its owners were still rich.', 'left'),
 ('s2', .9, 4.7, 'Because everyone on the island of Yap\nremembered whose it was.', 'top'),
 ('s2', 5.4, 9.5, 'The stone was never the money.\nThe memory was.', 'low'),
 ('s3', .7, 4.0, 'But memory can be rewritten.', 'low'),
 ('s3', 7.7, 11.5, 'An island can trust its neighbours.\nEight billion strangers can\u2019t.', 'low'),
 ('s4', .6, 3.7, 'Bitcoin is a memory\nthat strangers can share.', 'lowleft'),
 ('s4', 4.1, 6.5, 'To seal each new page,\ncomputers race to guess a number.', 'lowleft'),
 ('s4', 6.7, 8.9, 'Close to a billion trillion guesses.\nEvery second.', 'lowleft'),
 ('s4', 10.4, 14.5, 'Until, about every ten minutes, one fits.', 'low'),
 ('s4', 10.9, 14.5, 'THE FIRST SEAL  \u00b7  3 JANUARY 2009', 'tag'),
 ('s5', .8, 4.6, 'Every page carries the seal\nof the page before it.', 'low'),
 ('s5', 5.0, 6.9, 'So change one old page\u2026', 'low'),
 ('s5', 7.4, 10.3, '\u2026and every page after it breaks.', 'low'),
 ('s5', 12.2, 16.5, 'And everyone else\u2019s copy is still standing.', 'low'),
 ('s6', .6, 3.8, 'Whoever finds a seal\nis paid in new coins.', 'right'),
 ('s6', 4.2, 6.9, 'Every four years,\nthe payment halves.', 'right'),
 ('s6', 7.3, 10.6, 'So there will only\never be 21 million.', 'right'),
 ('s7', .8, 3.7, 'No stone. No bank. No king.', 'left'),
 ('s7', 4.1, 6.9, 'Just a memory,\ntoo heavy to rewrite.', 'left'),
 ('title', .15, 2.75, 'Bitcoin', 'title'),
 ('s8', 1.45, 3.9, 'You may have noticed the numbers\nin the corner.', 'low'),
 ('s8', 4.0, 7.6, 'Every second of this film is sealed\nto the second before it.', 'low'),
 ('s8', 8.1, 11.4, 'Change a single frame,\nand everything after it breaks.', 'low'),
 ('s8', 12.0, 16.0, 'This was never a film\nabout a blockchain.', 'sideL'),
 ('s8', 13.5, 16.0, 'This film is one.', 'sideR'),
 ('s8', 16.7, 19.6, 'Don\u2019t trust it. Verify it.', 'mid'),
]
