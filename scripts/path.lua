-- Luanti uses y for height. Facing +z puts the wall behind the camera.
local distance = tonumber(minetest.settings:get("wall_distance"))
minetest.register_on_joinplayer(function(player)
    local start = {x=0, y=150.5, z=0}
    player:set_pos(start)
    minetest.emerge_area({x=-26,y=124,z=-34}, {x=26,y=178,z=26},
        function(_, _, left)
            if left ~= 0 then return end
            for x = -10, 10 do
                for z = -16, 18 do
                    local marker = math.abs(x) == 2 and z % 2 == 0
                    minetest.set_node({x=x, y=150, z=z},
                        {name=marker and "mcl_core:wood" or "mcl_core:stone"})
                end
            end
            if distance > 0 then
                for x = -2, 2 do
                    for y = 151, 153 do
                        minetest.set_node({x=x,y=y,z=-distance}, {name="mcl_core:stone"})
                    end
                end
            end
            player:set_pos(start)
            player:set_look_horizontal(0)
            player:set_look_vertical(math.rad(18))
            minetest.set_timeofday(0.5)
            minetest.log("action", "Test path ready")
        end)
end)
