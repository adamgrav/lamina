{
  description = "Lamina HTML field reader for Blood";
  inputs.nixpkgs.url = "https://channels.nixos.org/nixpkgs-unstable/nixexprs.tar.zst";
  outputs = { nixpkgs, ... }: {
    devShells = nixpkgs.lib.genAttrs [ "aarch64-darwin" "x86_64-linux" ] (system:
      let
        pkgs = import nixpkgs { inherit system; };
        linux = pkgs.stdenv.hostPlatform.isLinux;
        llvm = pkgs.llvmPackages_21;
        shell = { withBench ? false, withWasm ? false }: pkgs.mkShellNoCC ({
          packages = [ (import ./nix/blood.nix { inherit pkgs; }) pkgs.python3 ]
            ++ pkgs.lib.optionals linux [ pkgs.clang pkgs.lld ]
            ++ pkgs.lib.optionals (linux && withBench) [ pkgs.libxml2 pkgs.time ]
            ++ pkgs.lib.optionals withWasm [ pkgs.nodejs_24 ];
          NIX_LDFLAGS = pkgs.lib.optionalString (linux && withBench)
            "-rpath ${pkgs.lib.getLib pkgs.libxml2}/lib";
          BLOOD_CC = if linux then "clang" else "/usr/bin/clang";
          shellHook = "unset DEVELOPER_DIR SDKROOT\n" + pkgs.lib.optionalString withBench (
            if linux then ''export NIX_CFLAGS_COMPILE="-I${pkgs.lib.getDev pkgs.libxml2}/include/libxml2 ''${NIX_CFLAGS_COMPILE:-}"''
            else ''export CPATH="$(xcrun --show-sdk-path)/usr/include/libxml2"''
          );
        } // pkgs.lib.optionalAttrs withWasm {
          LAMINA_WASM_CC = "${llvm.clang-unwrapped}/bin/clang";
          BLOOD_WASM_LD = "${llvm.lld}/bin/wasm-ld";
        });
      in {
        default = shell { withBench = true; };
        library = shell {};
        playground = shell { withWasm = true; };
      });
  };
}
