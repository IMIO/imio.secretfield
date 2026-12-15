"""The value of a secret field."""

from ZPublisher import zpublish

import hmac

MASK = "********"


# A Secret always holds a value. A secret field with nothing stored holds
# None.
#
# Zope publishes an object that has a docstring: a URL to the object, or to a
# method of the object, gives its result to the browser. The class and its
# methods must thus have no docstring, and the class is marked as not
# publishable.
#
# The class must not be callable. Page templates and the diff tool call each
# callable value that they find.
@zpublish(False)
class Secret:
    __slots__ = ("_value",)

    def __init__(self, value):
        if not isinstance(value, str):
            raise TypeError("A Secret holds a str.")
        if not value:
            raise ValueError("A Secret always holds a value.")
        object.__setattr__(self, "_value", value)

    # Return the plain text.
    def reveal(self):
        return self._value

    # Return the last characters of the plain text. Return an empty string
    # when the hint is more than half of the value.
    def hint(self, length):
        if length <= 0 or len(self._value) < 2 * length:
            return ""
        return self._value[-length:]

    def __str__(self):
        return MASK

    def __repr__(self):
        return f"Secret({MASK!r})"

    def __eq__(self, other):
        if not isinstance(other, Secret):
            return NotImplemented
        # A text from JSON can hold a lone surrogate.
        return hmac.compare_digest(
            self._value.encode(errors="surrogatepass"),
            other._value.encode(errors="surrogatepass"),
        )

    def __hash__(self):
        return hash((Secret, self._value))

    def __setattr__(self, name, value):
        raise AttributeError("A Secret cannot change.")

    def __delattr__(self, name):
        raise AttributeError("A Secret cannot change.")

    # The state is a dict. More keys can come later.
    def __getstate__(self):
        return {"value": self._value}

    def __setstate__(self, state):
        object.__setattr__(self, "_value", state["value"])
