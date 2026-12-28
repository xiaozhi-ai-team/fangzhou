import org.objectweb.asm.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import java.io.*;
public class PatchShadow {
  public static void main(String[] a) throws Exception {
    Path jar = Paths.get(a[0]);
    String entry = "org/robolectric/shadows/ShadowLauncherApps.class";
    byte[] cls = null;
    try (ZipFile z = new ZipFile(jar.toFile())) {
      cls = z.getInputStream(z.getEntry(entry)).readAllBytes();
    }
    ClassReader cr = new ClassReader(cls);
    ClassWriter cw = new ClassWriter(cr, 0);
    Set<String> targets = Set.of("registerPackageInstallerSessionCallback",
                                  "unregisterPackageInstallerSessionCallback",
                                  "startPackageInstallerSessionDetailsActivity",
                                  "getAllPackageInstallerSessions");
    cr.accept(new ClassVisitor(Opcodes.ASM9, cw) {
      public MethodVisitor visitMethod(int acc, String name, String desc, String sig, String[] ex) {
        MethodVisitor mv = super.visitMethod(acc, name, desc, sig, ex);
        if (!targets.contains(name)) return mv;
        return new MethodVisitor(Opcodes.ASM9, mv) {
          public void visitCode() {
            mv.visitCode();
            if (name.equals("getAllPackageInstallerSessions")) {
              mv.visitMethodInsn(Opcodes.INVOKESTATIC, "java/util/Collections",
                  "emptyList", "()Ljava/util/List;", false);
              mv.visitInsn(Opcodes.ARETURN);
              mv.visitMaxs(1, 1);
            } else {
              mv.visitInsn(Opcodes.RETURN);
              mv.visitMaxs(0, 4);
            }
            mv.visitEnd();
          }
          public void visitInsn(int op) {}
          public void visitVarInsn(int op, int v) {}
          public void visitTypeInsn(int op, String t) {}
          public void visitFieldInsn(int op, String o, String n, String d) {}
          public void visitMethodInsn(int op, String o, String n, String d, boolean i) {}
          public void visitJumpInsn(int op, Label l) {}
          public void visitLabel(Label l) {}
          public void visitLdcInsn(Object v) {}
          public void visitIincInsn(int v, int i) {}
          public void visitTableSwitchInsn(int min, int max, Label d, Label... l) {}
          public void visitLookupSwitchInsn(Label d, int[] k, Label[] l) {}
          public void visitMultiANewArrayInsn(String d, int dims) {}
          public void visitTryCatchBlock(Label s, Label e, Label h, String t) {}
          public void visitLocalVariable(String n, String d, String s, Label st, Label en, int i) {}
          public void visitLineNumber(int line, Label s) {}
          public void visitFrame(int t, int nl, Object[] l, int ns, Object[] s) {}
          public void visitMaxs(int ms, int ml) {}
          public void visitEnd() {}
        };
      }
    }, 0);
    byte[] patched = cw.toByteArray();
    Path tmp = jar.resolveSibling(jar.getFileName() + ".tmp");
    try (ZipFile z = new ZipFile(jar.toFile());
         ZipOutputStream out = new ZipOutputStream(Files.newOutputStream(tmp))) {
      var en = z.entries();
      while (en.hasMoreElements()) {
        ZipEntry e = en.nextElement();
        out.putNextEntry(new ZipEntry(e.getName()));
        out.write(e.getName().equals(entry) ? patched : z.getInputStream(e).readAllBytes());
        out.closeEntry();
      }
    }
    Files.move(tmp, jar, StandardCopyOption.REPLACE_EXISTING);
    System.out.println("patched " + entry + " in " + jar);
  }
}
