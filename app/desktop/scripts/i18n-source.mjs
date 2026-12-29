// Collects Vietnamese strings from TypeScript sources through the compiler API.
import { readFileSync } from "node:fs";
import ts from "typescript";

export const VIETNAMESE = /[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]/i;

export const templateKey = (node) =>
  node.head.text + node.templateSpans.map((span, i) => `{${i}}${span.literal.text}`).join("");

const isStatic = (node) => ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node);

/** Returns { key, node, template, compared, translated, concatenated, line } for every Vietnamese string. */
export function collect(path) {
  const source = ts.createSourceFile(path, readFileSync(path, "utf8"), ts.ScriptTarget.Latest, true);
  const found = [];
  const add = (node, key, template) => {
    const parent = node.parent;
    found.push({
      key, node, template,
      compared: ts.isBinaryExpression(parent) && /^[!=]==?$/.test(parent.operatorToken.getText()),
      translated: ts.isCallExpression(parent) && parent.expression.getText() === "t" && parent.arguments[0] === node,
      concatenated: ts.isBinaryExpression(parent) && parent.operatorToken.kind === ts.SyntaxKind.PlusToken,
      line: source.getLineAndCharacterOfPosition(node.getStart()).line + 1,
    });
  };
  const visit = (node) => {
    if (isStatic(node) && VIETNAMESE.test(node.text)) add(node, node.text, false);
    else if (ts.isTemplateExpression(node) && VIETNAMESE.test(templateKey(node).replace(/\{\d+\}/g, ""))) {
      add(node, templateKey(node), true);
    }
    ts.forEachChild(node, visit);
  };
  visit(source);
  return found;
}
