package dev.zepto.cobblemonranger.compat;

import dev.zepto.cobblemonranger.CobblemonRanger;
import dev.zepto.cobblemonranger.hq.RangerHqMenu;
import dev.zepto.cobblemonranger.item.StylerItem;
import dev.zepto.cobblemonranger.item.StylerStats;
import dev.zepto.cobblemonranger.item.StylerUpgradeItem;
import dev.zepto.cobblemonranger.registry.ModItems;
import dev.zepto.cobblemonranger.registry.ModMenus;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.constants.VanillaTypes;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.gui.drawable.IDrawableStatic;
import mezz.jei.api.gui.ingredient.IRecipeSlotsView;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.RecipeIngredientRole;
import mezz.jei.api.recipe.RecipeType;
import mezz.jei.api.recipe.category.IRecipeCategory;
import mezz.jei.api.registration.IRecipeCatalystRegistration;
import mezz.jei.api.registration.IRecipeCategoryRegistration;
import mezz.jei.api.registration.IRecipeRegistration;
import mezz.jei.api.registration.IRecipeTransferRegistration;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

import java.util.Arrays;
import java.util.List;

/**
 * Shows styler upgrades in JEI as "Ranger HQ Terminal" recipes: styler + module + material gives the upgraded styler,
 * laid out like the terminal's upgrade bench. The terminal block is the catalyst, and JEI's [+] button moves the
 * pieces into an open terminal. Only loaded when JEI is installed.
 */
@JeiPlugin
public final class JeiCompat implements IModPlugin {
    public static final RecipeType<Upgrade> UPGRADE =
            RecipeType.create(CobblemonRanger.MOD_ID, "styler_upgrade", Upgrade.class);

    /** One upgrade module's install recipe, shown with every styler colour in turn. */
    public record Upgrade(StylerUpgradeItem module) {
        List<ItemStack> stylers() {
            return ModItems.STYLERS.values().stream().map(item -> new ItemStack(item.get())).toList();
        }

        /** Same order as {@link #stylers()}, so JEI cycles each colour's result alongside it. */
        List<ItemStack> results() {
            return stylers().stream().map(stack -> {
                StylerItem.setStats(stack, StylerStats.DEFAULT.upgraded(module.getStat()));
                return stack;
            }).toList();
        }
    }

    @Override
    public ResourceLocation getPluginUid() {
        return CobblemonRanger.id("jei_plugin");
    }

    @Override
    public void registerCategories(IRecipeCategoryRegistration registration) {
        registration.addRecipeCategories(new UpgradeCategory(registration.getJeiHelpers().getGuiHelper()));
    }

    @Override
    public void registerRecipes(IRecipeRegistration registration) {
        registration.addRecipes(UPGRADE, Arrays.stream(StylerStats.Stat.values()).map(JeiCompat::module)
                .map(Upgrade::new).toList());
        // The terminal also charges stylers and hands out missions; keep the overview on the info tab.
        List<ItemStack> modules = List.of(new ItemStack(ModItems.ENERGY_UPGRADE.get()),
                new ItemStack(ModItems.LINE_UPGRADE.get()), new ItemStack(ModItems.POWER_UPGRADE.get()),
                new ItemStack(ModItems.RANGER_HQ.get()));
        registration.addIngredientInfo(modules, VanillaTypes.ITEM_STACK,
                Component.translatable("info.cobblemonranger.hq_upgrades"));
    }

    @Override
    public void registerRecipeCatalysts(IRecipeCatalystRegistration registration) {
        registration.addRecipeCatalyst(ModItems.RANGER_HQ.get(), UPGRADE);
    }

    @Override
    public void registerRecipeTransferHandlers(IRecipeTransferRegistration registration) {
        // Recipe slots 0-2 (styler, module, material) match the terminal's slots 0-2; then the player's 36 slots.
        registration.addRecipeTransferHandler(RangerHqMenu.class, ModMenus.RANGER_HQ.get(), UPGRADE,
                RangerHqMenu.STYLER_SLOT, 3, 3, 36);
    }

    private static StylerUpgradeItem module(StylerStats.Stat stat) {
        return switch (stat) {
            case ENERGY -> ModItems.ENERGY_UPGRADE.get();
            case LINE -> ModItems.LINE_UPGRADE.get();
            case POWER -> ModItems.POWER_UPGRADE.get();
        };
    }

    private static final class UpgradeCategory implements IRecipeCategory<Upgrade> {
        private static final int WIDTH = 132;
        private static final int HEIGHT = 36;
        private final IDrawable icon;
        private final IDrawableStatic plus;
        private final IDrawableStatic arrow;

        UpgradeCategory(IGuiHelper guiHelper) {
            icon = guiHelper.createDrawableItemLike(ModItems.RANGER_HQ.get());
            plus = guiHelper.getRecipePlusSign();
            arrow = guiHelper.getRecipeArrow();
        }

        @Override
        public RecipeType<Upgrade> getRecipeType() {
            return UPGRADE;
        }

        @Override
        public Component getTitle() {
            return Component.translatable("jei.cobblemonranger.styler_upgrade");
        }

        @Override
        public IDrawable getIcon() {
            return icon;
        }

        @Override
        public int getWidth() {
            return WIDTH;
        }

        @Override
        public int getHeight() {
            return HEIGHT;
        }

        @Override
        public void setRecipe(IRecipeLayoutBuilder builder, Upgrade recipe, IFocusGroup focuses) {
            builder.addSlot(RecipeIngredientRole.INPUT, 1, 5).setStandardSlotBackground()
                    .addItemStacks(recipe.stylers());
            builder.addSlot(RecipeIngredientRole.INPUT, 37, 5).setStandardSlotBackground()
                    .addItemStack(new ItemStack(recipe.module()));
            builder.addSlot(RecipeIngredientRole.INPUT, 55, 5).setStandardSlotBackground()
                    .addItemStack(new ItemStack(StylerUpgradeItem.material(recipe.module().getStat())));
            builder.addSlot(RecipeIngredientRole.OUTPUT, 109, 5).setOutputSlotBackground()
                    .addItemStacks(recipe.results());
        }

        @Override
        public void draw(Upgrade recipe, IRecipeSlotsView slots, GuiGraphics graphics, double mouseX,
                         double mouseY) {
            plus.draw(graphics, 21, 7);
            arrow.draw(graphics, 79, 5);
            Font font = Minecraft.getInstance().font;
            Component note = Component.translatable("jei.cobblemonranger.styler_upgrade.note",
                    StylerStats.MAX_LEVEL + 1);
            graphics.drawString(font, note, (WIDTH - font.width(note)) / 2, 27, 0xFF808080, false);
        }
    }
}
