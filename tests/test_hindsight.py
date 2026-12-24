from tjlbt.hindsight import mark, same_company


def test_a_split_or_a_new_ticker_is_the_same_company_but_equal_dollars_are_not():
    a = mark(10.0, 11.0, 9.5, 10.5, 2_000_000)
    assert same_company(a, mark(100.0, 110.0, 95.0, 105.0, 200_000))        # after a 1-for-10 reverse split
    assert not same_company(a, mark(21.0, 21.4, 20.8, 21.0, 1_000_000))     # another stock with the same dollars that day
    assert not same_company(a, None)
