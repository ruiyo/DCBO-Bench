import pytest
from dcbo_bench import meta


def test_separation():
    data = meta.suite("scale", budget=80)
    train, test = data["train"], data["test"]
    model = meta.fit(train, seeds=[11])
    assert model["trials"] == 16
    assert sum(model["mean_ranks"]) == 10
    with pytest.raises(ValueError, match="overlap"):
        meta.test_frozen(model, train)
    with pytest.raises(ValueError, match="overlap"):
        meta.test_frozen(model, test, seeds=[11])
    with pytest.raises(ValueError, match="overlap"):
        meta.test_frozen(model, [(train[0][0], *test[0][1:])])
    a = meta.test_frozen(model, test, seeds=[12])
    assert a == meta.test_frozen(model, test, seeds=[12])
    assert len(a["trials"]) == 4
