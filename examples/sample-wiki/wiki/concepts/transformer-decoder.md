---
id: transformer-decoder
type: concept
title: Transformer decoder
aliases: [decoder-only transformer]
sources: [src-radford-2019]
status: active
created: 2026-12-04
updated: 2026-12-04
---
# Transformer decoder

## Summary
A stack of self-attention layers that predicts the next token from the tokens before it. [[src-radford-2019]]

## Relations
- is_a:: [[neural-network-architecture]]
- part_of:: [[gpt-2]]

## Explanation
Each layer lets every token look at earlier tokens only.