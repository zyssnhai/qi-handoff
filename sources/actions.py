"""Public relational programs, translated from the eight synthetic instructions."""
X = 'x'
A = 'a'
B = 'b'
TX = ['time', X]
CX = ['colour', X]
NOT_A = ['ne', X, A]
NOT_B = ['ne', X, B]
BEFORE_B = ['lt', TX, ['time', B]]
LEFT_OF_B = ['lt', X, B]
RIGHT_OF_A = ['lt', A, X]
NEAREST = [['abs', ['minus', X, B]], TX]
BY_TIME = [TX]
LAST_FIRST = [['neg', TX]]
INTERIOR = [[RIGHT_OF_A, LEFT_OF_B], BY_TIME]


def neighbour(direction):
    return [[['eq', X, ['plus', B, direction]]], [X]]


def same_colour(reference):
    return [[NOT_B, ['eq', CX, ['colour', reference]]], NEAREST]


# [First, continuation requiring only B, continuation referring also to A]
TRIPLES = [
    [
        [[NOT_A, ['eq', CX, 0]], BY_TIME],
        [[BEFORE_B], LAST_FIRST],
        [[BEFORE_B, NOT_A], LAST_FIRST],
    ],
    [
        [[NOT_A], [['neg', CX], TX]],
        same_colour(B),
        same_colour(A),
    ],
    [
        [[RIGHT_OF_A, ['ne', CX, 1]], [X], ['eq', CX, 0]],
        [[LEFT_OF_B], BY_TIME],
        INTERIOR,
    ],
    [
        [[NOT_A, ['run', X, A]], BY_TIME],
        neighbour(1),
        neighbour(['sign', ['minus', A, B]]),
    ],
]
