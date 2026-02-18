from django import template

register = template.Library()


@register.filter(name="add_class")
def add_class(field, css):
    """
    Template filter to append CSS classes to form widgets.
    """
    existing_classes = field.field.widget.attrs.get("class", "")
    combined = (existing_classes + " " + css).strip()
    return field.as_widget(attrs={"class": combined})

