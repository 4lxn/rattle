import Lake
open Lake DSL

package «ptx-model»

@[default_target]
lean_lib PTXModel where
  globs := #[.submodules `PTXModel]
