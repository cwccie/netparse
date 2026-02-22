"""JunOS configuration parser.

JunOS configs use curly-brace delimited hierarchical blocks:
    system {
        host-name router1;
        services {
            ssh;
            netconf {
                ssh;
            }
        }
    }

- Statements end with semicolons
- Blocks are opened with '{' and closed with '}'
- Comments start with '#' or '/*...*/'
- 'inactive:' prefix marks deactivated statements
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Regex to strip block comments
_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)


class JunosParser:
    """Parser for JunOS curly-brace style configurations."""

    def parse(self, text: str) -> dict[str, Any]:
        """Parse a JunOS configuration into a structured dict.

        Returns a nested dict mirroring the JunOS hierarchy.
        Leaf statements (ending with ;) become list entries under "_statements".
        """
        # Strip block comments
        text = _BLOCK_COMMENT_RE.sub("", text)
        tokens = self._tokenize(text)
        result = self._parse_block(tokens, 0)
        result["_vendor"] = "junos"
        return result

    def _tokenize(self, text: str) -> list[str]:
        """Tokenize JunOS config into meaningful tokens.

        Tokens are: '{', '}', full statements (ending with ';'),
        and block header words.
        """
        tokens: list[str] = []
        lines = text.splitlines()

        for line in lines:
            line = line.strip()

            # Skip empty lines and line comments
            if not line or line.startswith("#") or line.startswith("//"):
                continue

            # Strip inline comments (# style)
            if " #" in line:
                line = line[: line.index(" #")].strip()
            if " //" in line:
                line = line[: line.index(" //")].strip()

            if not line:
                continue

            # Handle lines with braces and semicolons
            # JunOS can have "word1 word2 {" or "word1 word2;" or just "}" on a line
            # We need to handle "key value;" and "key {" patterns

            if line == "}":
                tokens.append("}")
            elif line.endswith("{"):
                # Block header: "system {" or "interfaces ge-0/0/0 {"
                header = line[:-1].strip()
                if header:
                    tokens.append(header)
                tokens.append("{")
            elif line.endswith("}"):
                # Closing brace with possible content before: rare but handle it
                # e.g., "inactive: foo }" — unusual but defensive
                content = line[:-1].strip()
                if content:
                    if content.endswith(";"):
                        tokens.append(content)
                    else:
                        tokens.append(content)
                tokens.append("}")
            elif ";" in line:
                # Could be multiple statements on one line (rare)
                parts = line.split(";")
                for part in parts:
                    part = part.strip()
                    if part:
                        tokens.append(part + ";")
            else:
                # Continuation line or bare keyword — treat as token
                tokens.append(line)

        return tokens

    def _parse_block(self, tokens: list[str], pos: int) -> dict[str, Any]:
        """Parse tokens into a nested dict starting from position `pos`.

        Returns the parsed dict. Modifies `pos` tracking via list index.
        Uses a stack-based approach instead of recursion for robustness.
        """
        # Use a wrapper to parse recursively with mutable position tracking
        result, _ = self._parse_block_inner(tokens, pos)
        return result

    def _parse_block_inner(
        self, tokens: list[str], pos: int
    ) -> tuple[dict[str, Any], int]:
        """Inner recursive block parser.

        Returns (parsed_dict, next_position).
        """
        result: dict[str, Any] = {}
        statements: list[str] = []

        while pos < len(tokens):
            token = tokens[pos]

            if token == "}":
                pos += 1
                break
            elif token == "{":
                # Opening brace without a header (top-level or error) — skip
                pos += 1
                inner, pos = self._parse_block_inner(tokens, pos)
                # Merge inner into result
                for k, v in inner.items():
                    if k == "_statements":
                        statements.extend(v)
                    else:
                        result[k] = v
            elif token.endswith(";"):
                # Leaf statement
                stmt = token[:-1].strip()
                # Handle "inactive: " prefix
                inactive = False
                if stmt.startswith("inactive:"):
                    inactive = True
                    stmt = stmt[len("inactive:"):].strip()

                # Try to parse "key value" pairs
                parts = stmt.split(None, 1)
                if len(parts) == 2 and not inactive:
                    key, value = parts
                    # If key already exists as a list, append
                    if key in result:
                        existing = result[key]
                        if isinstance(existing, list):
                            existing.append(value)
                        else:
                            result[key] = [existing, value]
                    else:
                        result[key] = value
                else:
                    prefix = "[inactive] " if inactive else ""
                    statements.append(prefix + stmt)
                pos += 1
            else:
                # Block header — next token should be '{'
                header = token
                # Handle "inactive: " prefix on blocks
                inactive = False
                if header.startswith("inactive:"):
                    inactive = True
                    header = header[len("inactive:"):].strip()

                pos += 1
                if pos < len(tokens) and tokens[pos] == "{":
                    pos += 1  # consume '{'
                    inner, pos = self._parse_block_inner(tokens, pos)

                    block_key = header
                    if inactive:
                        block_key = f"[inactive] {header}"

                    # Handle multiple blocks with the same base name
                    # e.g., "interface ge-0/0/0" and "interface ge-0/0/1"
                    # Split into category + instance if space-separated
                    parts = header.split(None, 1)
                    if len(parts) == 2:
                        category, instance = parts
                        if inactive:
                            category = f"[inactive] {category}"
                        if category not in result:
                            result[category] = {}
                        if isinstance(result[category], dict) and "_statements" not in result.get(category, {}):
                            result[category][instance] = inner
                        else:
                            result[category] = {instance: inner}
                    else:
                        if block_key in result and isinstance(result[block_key], dict):
                            # Merge into existing
                            result[block_key].update(inner)
                        else:
                            result[block_key] = inner
                else:
                    # Header without opening brace — treat as statement
                    prefix = "[inactive] " if inactive else ""
                    statements.append(prefix + header)

        if statements:
            result["_statements"] = statements

        return result, pos
