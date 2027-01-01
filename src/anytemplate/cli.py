#
# Copyright (C) 2015 Satoru SATOH <ssato @ redhat.com>
# License: MIT
#
"""
CLI frontend for various template engines.
"""
from __future__ import absolute_import, annotations
from __future__ import print_function

import argparse
import logging
import os
import sys
import typing

import anytemplate.api
import anytemplate.globals
import anytemplate.utils

if typing.TYPE_CHECKING:
    import collections.abc


LOGGER = anytemplate.globals.LOGGER


def option_parser():
    """
    :return: Option parsing object :: optparse.OptionParser
    """
    defaults = {
        "template_paths": [], "contexts": [], "schema": None,
        "output": '-', "engine": None, "list_engines": False,
        "verbose": 1
    }
    psr = argparse.ArgumentParser()
    psr.set_defaults(**defaults)

    psr.add_argument("template", type=str, nargs="?",
                     help="Template file path")
    psr.add_argument("-T", "--template-path", action="append",
                     dest="template_paths",
                     help="Template search path can be specified multiple "
                          "times. Note: Dir in which given template exists is "
                          "always included in the search paths (at the end of "
                          "the path list) regardless of this option. ")
    psr.add_argument("-C", "--context", action="append", dest="contexts",
                     help="Specify file path and optionally its filetype, to "
                          "provides context data to instantiate templates. "
                          " The option argument's format is "
                          " [type:]<file_name_or_path_or_glob_pattern>"
                          " ex. -C json:common.json -C ./specific.yaml -C "
                          "yaml:test.dat, -C yaml:/etc/foo.d/*.conf")
    psr.add_argument("-s", "--schema",
                     help="JSON schema file in any formats anyconfig "
                          "supports, to validate context files")
    psr.add_argument("-E", "--engine",
                     help="Specify template engine name such as 'jinja2'")
    psr.add_argument("--jinja2-extension", action="append", metavar="NAME",
                     dest="jinja2_extensions",
                     help="Enable a Jinja2 extension such as jinja2.ext.do. "
                          "May be repeated. Implies -E jinja2.")
    psr.add_argument("-L", "--list-engines", action="store_true",
                     help="List supported template engines in your "
                          "environment")
    psr.add_argument("-o", "--output", help="Output filename [stdout]")
    psr.add_argument("-v", "--verbose", action="store_const", const=0,
                     help="Verbose mode")
    psr.add_argument("-q", "--quiet", action="store_const", const=2,
                     dest="verbose", help="Quiet mode")
    return psr


def get_loglevel(level):
    """
    Set log level.

    >>> assert get_loglevel(2) == logging.WARN
    >>> assert get_loglevel(10) == logging.INFO
    """
    try:
        return [logging.DEBUG, logging.INFO, logging.WARN][level]
    except IndexError:
        return logging.INFO


def read_content_from_contexts_itr(
    paths: list[str]
) -> collections.abc.Iterator[str]:
    """Read content from context files given as paths."""
    for cpath in paths:
        if ":" in cpath:
            cpath = cpath.split(":")[-1]

        with open(cpath, encoding="utf-8") as ctxf:
            yield ctxf.read()


def main(argv=None):
    """
    Entrypoint.
    """
    if argv is None:
        argv = sys.argv

    psr = option_parser()
    args = psr.parse_args(argv[1:])

    if not args.template:
        if args.list_engines:
            ecs = anytemplate.api.list_engines()
            print(", ".join(f"{e.name()} ({e.priority()})" for e in ecs))
            sys.exit(0)
        else:
            psr.print_usage()
            sys.exit(1)

    LOGGER.setLevel(get_loglevel(args.verbose))

    cls_args = None
    if args.jinja2_extensions:
        if args.engine not in (None, "jinja2"):
            psr.error("--jinja2-extension requires the jinja2 engine")
        args.engine = "jinja2"
        cls_args = {"extensions": args.jinja2_extensions}

    ctx = {}

    if args.contexts:
        LOGGER.info("Loading contexts: %r ...", args.contexts[:3])
        ctx = anytemplate.utils.parse_and_load_contexts(args.contexts,
                                                        args.schema)
        if not ctx:
            LOGGER.warning(
                "Empty contexts?: paths=%s, contents=%s",
                ",".join(args.contexts),
                os.linesep.join(
                    list(read_content_from_contexts_itr(args.contexts))
                )
            )

    anytemplate.api.render_to(args.template, ctx, args.output,
                              at_paths=args.template_paths,
                              at_engine=args.engine, at_ask_missing=True,
                              at_cls_args=cls_args)
    sys.exit(0)


if __name__ == '__main__':
    main(sys.argv)
