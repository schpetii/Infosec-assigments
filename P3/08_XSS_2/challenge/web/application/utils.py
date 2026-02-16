from string import whitespace


def escape_string(value):
    tmp = value
    for x in whitespace:
        tmp = tmp.replace(x, '')

    return '' if '<SCRIPT' in tmp.upper() else value
