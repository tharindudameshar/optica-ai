import pytest

from ml.surrogate import SurrogateMeritModel


@pytest.mark.slow
def test_surrogate_train_and_predict():
    model = SurrogateMeritModel()
    meta = model.train("cooke_triplet", n_samples=25)
    assert meta["test_r2"] > -0.5
    from optical_core.catalog import create_lens

    lens = create_lens("cooke_triplet")
    pred = model.predict(lens, "cooke_triplet")
    assert pred >= 0
